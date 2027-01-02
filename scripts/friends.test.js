import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import {
	formatFriendUrl,
	getFriendLetter,
	loadFriendLinks,
	validateFriendSubmission,
	validateFriendsDirectory,
} from "../src/utils/friends-loader.ts";
import { runValidateFriends } from "./validate-friends.js";

function createFixtureDir(t, files) {
	const dir = fs.mkdtempSync(path.join(os.tmpdir(), "hailuo-friends-"));
	t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
	for (const [relativePath, content] of Object.entries(files)) {
		const dest = path.join(dir, relativePath);
		fs.mkdirSync(path.dirname(dest), { recursive: true });
		fs.writeFileSync(dest, content, "utf8");
	}
	return dir;
}

test("repository friends directory passes validation", () => {
	const result = runValidateFriends();
	assert.ok(result.friends.length >= 1);
	const names = result.friends.map((item) => item.name);
	assert.ok(names.includes("Heky"));
});

test("accepts valid entries with optional avatar (URL, empty string, null, or omitted)", (t) => {
	const dir = createFixtureDir(t, {
		"README.md": "# Guide\n",
		"alice.json": JSON.stringify({
			name: "Alice",
			url: "https://alice.example.com/",
			avatar: "https://img.example.com/alice.png",
		}),
		"bob.json": JSON.stringify({
			name: "Bob",
			url: "http://bob.example.org/blog",
		}),
		"charlie.json": `\uFEFF${JSON.stringify({
			name: "Charlie",
			url: "https://charlie.example.net",
			avatar: "",
		})}`,
		"dora.json": JSON.stringify({
			name: "Dora",
			url: "https://dora.example.io/",
			avatar: null,
		}),
	});

	const { friends, errors } = validateFriendsDirectory(dir);
	assert.deepEqual(errors, []);
	assert.equal(friends.length, 4);
	assert.deepEqual(
		friends.map((item) => item.name),
		["Alice", "Bob", "Charlie", "Dora"],
	);
	assert.equal(friends[0].avatar, "https://img.example.com/alice.png");
	assert.equal(friends[1].avatar, "");
	assert.equal(friends[2].avatar, "");
	assert.equal(friends[3].avatar, "");
});

test("rejects missing required fields and unsupported keys", () => {
	const missingName = validateFriendSubmission(
		{ url: "https://example.com/" },
		"friends/a.json",
	);
	assert.ok(missingName.errors.some((msg) => msg.includes('"name"')));

	const missingUrl = validateFriendSubmission(
		{ name: "Alice" },
		"friends/b.json",
	);
	assert.ok(missingUrl.errors.some((msg) => msg.includes('"url"')));

	const extraKey = validateFriendSubmission(
		{ name: "Alice", url: "https://example.com/", weight: 999 },
		"friends/c.json",
	);
	assert.ok(
		extraKey.errors.some((msg) => msg.includes('不支持的字段 "weight"')),
	);
});

test("rejects unsafe or invalid url and avatar values", () => {
	const xssUrl = validateFriendSubmission(
		{ name: "Bad", url: "javascript:alert(1)" },
		"friends/xss.json",
	);
	assert.ok(xssUrl.errors.some((msg) => msg.includes("http:// 或 https://")));

	const localAvatar = validateFriendSubmission(
		{
			name: "Local",
			url: "https://example.com/",
			avatar: "/favicon/favicon-light-32.png",
		},
		"friends/local.json",
	);
	assert.ok(localAvatar.errors.some((msg) => msg.includes('"avatar"')));

	const dataAvatar = validateFriendSubmission(
		{
			name: "Data",
			url: "https://example.com/",
			avatar: "data:image/png;base64,AAAA",
		},
		"friends/data.json",
	);
	assert.ok(
		dataAvatar.errors.some((msg) => msg.includes("http:// 或 https://")),
	);

	const localhostUrl = validateFriendSubmission(
		{ name: "Localhost", url: "http://localhost:3000/" },
		"friends/lh.json",
	);
	assert.ok(localhostUrl.errors.some((msg) => msg.includes("公网域名")));
});

test("rejects invalid filenames, subdirectories, malformed JSON, and duplicate URLs", (t) => {
	const dir = createFixtureDir(t, {
		"bad name.json": JSON.stringify({
			name: "Space",
			url: "https://space.example.com/",
		}),
		"broken.json": "{ not valid json",
		"sub/nested.json": JSON.stringify({
			name: "Nested",
			url: "https://nested.example.com/",
		}),
		"first.json": JSON.stringify({
			name: "First",
			url: "https://dup.example.com/",
		}),
		"second.json": JSON.stringify({
			name: "Second",
			url: "http://dup.example.com",
		}),
	});

	const { errors } = validateFriendsDirectory(dir);
	assert.ok(errors.some((msg) => msg.includes("bad name.json")));
	assert.ok(errors.some((msg) => msg.includes("broken.json")));
	assert.ok(errors.some((msg) => msg.includes("不支持子目录")));
	assert.ok(errors.some((msg) => msg.includes("重复")));
});

test("loadFriendLinks converts submissions and throws on invalid data", (t) => {
	const validDir = createFixtureDir(t, {
		"heky.json": JSON.stringify({
			name: "Heky",
			url: "https://blog.heky.top/",
		}),
	});
	const loaded = loadFriendLinks(validDir, [
		{
			title: "Pinned",
			imgurl: "",
			desc: "Manual entry",
			siteurl: "https://pinned.example.com/",
			tags: ["Tech"],
			weight: 10,
			enabled: true,
		},
	]);
	assert.equal(loaded.length, 2);
	assert.equal(loaded[0].title, "Pinned");
	assert.equal(loaded[1].title, "Heky");
	assert.equal(loaded[1].imgurl, "");

	const badDir = createFixtureDir(t, {
		"bad.json": JSON.stringify({ name: "OnlyName" }),
	});
	assert.throws(() => loadFriendLinks(badDir), /友链数据校验失败/);
});

test("display helpers format URLs and Unicode initials safely", () => {
	assert.equal(getFriendLetter("heky"), "H");
	assert.equal(getFriendLetter("海螺"), "海");
	assert.equal(getFriendLetter("🌟星河"), "🌟");
	assert.equal(getFriendLetter("   "), "?");
	assert.equal(formatFriendUrl("https://blog.heky.top/"), "blog.heky.top");
	assert.equal(
		formatFriendUrl("https://github.com/Hailuo4ever/"),
		"github.com/Hailuo4ever",
	);
});
