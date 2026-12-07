// web-ext build/lint config (T-SPELLS-XPI-1).
//
// Excludes model weights from the packaged .xpi without deleting them from the
// source tree. The Edge-tier ONNX classifier (models/textattack/.../model.onnx)
// and any Phi-4/ONNX weight files must never ship inside the extension bundle;
// they are fetched/managed separately by the native host, not vendored in git
// or in the add-on package (see repo .gitignore: models/, *.onnx, *.bin).
module.exports = {
  ignoreFiles: [
    'models/**',
    '**/*.onnx',
    '**/*.bin',
    'web-ext-config.cjs',
    '**/*.test.js',
    'test_*.js',
  ],
};
