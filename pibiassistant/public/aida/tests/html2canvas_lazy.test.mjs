import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import path from "node:path";
import { fileURLToPath } from "node:url";

const src = fs.readFileSync(
	path.join(path.dirname(fileURLToPath(import.meta.url)), "../../chat/widget/pao_core.js"),
	"utf8"
);

function load({ fail = false } = {}) {
	const appended = [];
	const window = {};
	const document = {
		currentScript: { src: "https://erp.example/assets/pibiassistant/chat/widget/pao_core.js?v=1.0-abc" },
		createElement: () => ({ remove() {} }),
		head: {
			appendChild(el) {
				appended.push(el.src);
				setTimeout(() => {
					if (fail) return el.onerror();
					window.html2canvas = { default: async (node) => `canvas:${node}` };
					window.html2canvas = window.html2canvas.default;
					el.onload();
				}, 0);
			},
		},
	};
	const ctx = { window, document };
	vm.createContext(ctx);
	vm.runInContext(src, ctx);
	return { window, appended };
}

test("html2canvas is a stub until first use, then loads the library once from libs/", async () => {
	const { window, appended } = load();
	assert.equal(typeof window.html2canvas, "function");
	assert.equal(appended.length, 0);
	const [a, b] = await Promise.all([window.html2canvas("body"), window.html2canvas("x")]);
	assert.equal(a, "canvas:body");
	assert.equal(b, "canvas:x");
	assert.deepEqual(appended, [
		"https://erp.example/assets/pibiassistant/chat/widget/libs/html2canvas-pro.min.js?v=1.0-abc",
	]);
});

test("a failed load rejects and the next call retries", async () => {
	const { window, appended } = load({ fail: true });
	await assert.rejects(window.html2canvas("body"));
	await assert.rejects(window.html2canvas("body"));
	assert.equal(appended.length, 2);
});
