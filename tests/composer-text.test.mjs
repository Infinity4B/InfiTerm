import assert from 'node:assert/strict';
import test from 'node:test';
import { cpLength, cpToIndex } from '../web/composer-text.js';

test('cursor conversion matches ZLE code points and textarea UTF-16 offsets', () => {
  for (const s of ['', 'ascii', '中文e\u0301', 'a🍎和🤖', '\ud800a\udc00', '🍎\udc00', '✈️👩🏽‍💻']) {
    assert.equal(cpLength(s), [...s].length);
    for (let i = -s.length - 1; i <= s.length + 1; i++) {
      assert.equal(cpToIndex(s, i), [...s].slice(0, i).join('').length);
      const prefix = s.slice(0, i);
      assert.equal(cpLength(prefix), [...prefix].length);
    }
  }
});
