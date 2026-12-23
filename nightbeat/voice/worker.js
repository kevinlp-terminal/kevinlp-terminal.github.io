// Turns dispatcher lines into radio-style audio samples, off the main thread.
// Speech engine: meSpeak 2.0.2 (eSpeak), GPL, https://www.npmjs.com/package/mespeak
var module = { exports: {} }, exports = module.exports;
importScripts('espeak.js');
var engine = module.exports;
module = { exports: {} };
var require = function () { return engine; };
importScripts('mespeak.js');
var voice = module.exports;
var ready = Promise.all(['config.json', 'en-us.json'].map(function (f) {
  return fetch(new URL(f, self.location.href)).then(function (r) { if (!r.ok) throw Error(f + ' ' + r.status); return r.json(); });
})).then(function (a) { voice.loadConfig(a[0]); voice.loadVoice(a[1]); });

function filter(x, rate, type, hz) { // one biquad pass
  var w = 2 * Math.PI * hz / rate, c = Math.cos(w), al = Math.sin(w) / 1.4, hi = type === 'high';
  var b1 = hi ? -(1 + c) : 1 - c, b0 = Math.abs(b1) / 2, a0 = 1 + al, x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (var i = 0; i < x.length; i++) {
    var y = (b0 * x[i] + b1 * x1 + b0 * x2 + 2 * c * y1 - (1 - al) * y2) / a0;
    x2 = x1; x1 = x[i]; y2 = y1; y1 = y; x[i] = y;
  }
}
onmessage = function (e) {
  ready.then(function () {
    var wav = Uint8Array.from(voice.speak(e.data.text, { rawdata: 'array', pitch: 42, speed: 158, wordgap: 1 }));
    var v = new DataView(wav.buffer), rate = v.getUint32(24, true), n = (wav.length - 44) >> 1, lead = Math.round(rate * .15);
    var x = new Float32Array(n + 2 * lead), peak = 0, i;
    for (i = 0; i < n; i++) x[i + lead] = v.getInt16(44 + 2 * i, true) / 32768;
    filter(x, rate, 'high', 280); filter(x, rate, 'low', 3400);
    for (i = 0; i < x.length; i++) peak = Math.max(peak, Math.abs(x[i]));
    for (i = 0; i < x.length; i++) x[i] = Math.tanh(x[i] / (peak || 1) * 2.6) * .7 + (Math.random() - .5) * .035;
    postMessage({ id: e.data.id, rate: rate, pcm: x }, [x.buffer]);
  }).catch(function (err) { postMessage({ id: e.data.id, error: String(err) }); });
};
