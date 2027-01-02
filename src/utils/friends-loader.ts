import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import type { FriendLink, FriendSubmission } from "../types/friendsConfig";

export type FriendSubmissionRecord = {
	id: string;
	file: string;
	name: string;
	url: string;
	avatar: string;
};

export type FriendEntryValidationResult = {
	entry?: FriendSubmission;
	errors: string[];
};

export type FriendsValidationResult = {
	friends: FriendSubmissionRecord[];
	errors: string[];
};

const ALLOWED_KEYS = new Set(["name", "url", "avatar"]);
const FILENAME_PATTERN = /^[a-zA-Z0-9][a-zA-Z0-9_-]*\.json$/;
const IGNORED_FILES = new Set(["README.md"]);
const MAX_NAME_LENGTH = 60;
const MAX_URL_LENGTH = 300;
const MAX_AVATAR_LENGTH = 500;
const BLOCKED_HOSTS = new Set(["127.0.0.1", "0.0.0.0"]);

function resolveDefaultFriendsDir(): string {
	const cwdFriendsDir = path.resolve(process.cwd(), "friends");
	if (fs.existsSync(cwdFriendsDir)) {
		return cwdFriendsDir;
	}
	return path.resolve(fileURLToPath(new URL("../../friends", import.meta.url)));
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
	return typeof value === "object" && value !== null && !Array.isArray(value);
}

function validateHttpUrl(
	value: unknown,
	fieldName: string,
	maxLength: number,
	sourceLabel: string,
): { value?: string; error?: string } {
	if (typeof value !== "string") {
		return { error: `${sourceLabel}: "${fieldName}" 必须是字符串` };
	}

	const trimmed = value.trim();
	if (!trimmed) {
		return { error: `${sourceLabel}: "${fieldName}" 不能为空` };
	}

	if (trimmed.length > maxLength) {
		return {
			error: `${sourceLabel}: "${fieldName}" 长度不能超过 ${maxLength} 个字符`,
		};
	}

	if (/\s/.test(trimmed)) {
		return { error: `${sourceLabel}: "${fieldName}" 不能包含空白字符` };
	}

	let parsed: URL;
	try {
		parsed = new URL(trimmed);
	} catch {
		return {
			error: `${sourceLabel}: "${fieldName}" 不是合法的 URL（需以 http:// 或 https:// 开头）`,
		};
	}

	if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
		return {
			error: `${sourceLabel}: "${fieldName}" 仅支持 http:// 或 https:// 协议`,
		};
	}

	const hostname = parsed.hostname.toLowerCase();
	if (
		!hostname.includes(".") ||
		hostname.startsWith(".") ||
		hostname.endsWith(".") ||
		BLOCKED_HOSTS.has(hostname) ||
		hostname.endsWith(".localhost") ||
		hostname.endsWith(".local")
	) {
		return {
			error: `${sourceLabel}: "${fieldName}" 必须包含有效的公网域名`,
		};
	}

	return { value: trimmed };
}

export function normalizeFriendUrl(rawUrl: string): string {
	try {
		const parsed = new URL(rawUrl.trim());
		const hostname = parsed.hostname.toLowerCase();
		const port = parsed.port ? `:${parsed.port}` : "";
		const pathname = parsed.pathname.replace(/\/+$/, "");
		return `${hostname}${port}${pathname}${parsed.search}`;
	} catch {
		return rawUrl.trim().toLowerCase();
	}
}

export function getFriendLetter(name: string): string {
	const trimmed = name.trim();
	if (!trimmed) return "?";
	const firstChar = Array.from(trimmed)[0];
	return firstChar ? firstChar.toUpperCase() : "?";
}

export function formatFriendUrl(rawUrl: string): string {
	try {
		const parsed = new URL(rawUrl.trim());
		const pathname = parsed.pathname.replace(/\/+$/, "");
		return `${parsed.host}${pathname}`;
	} catch {
		return rawUrl.trim();
	}
}

export function validateFriendSubmission(
	raw: unknown,
	sourceLabel: string,
): FriendEntryValidationResult {
	if (!isPlainObject(raw)) {
		return {
			errors: [
				`${sourceLabel}: 文件内容必须是一个 JSON 对象，例如 { "name": "昵称", "url": "https://example.com/" }`,
			],
		};
	}

	const errors: string[] = [];

	for (const key of Object.keys(raw)) {
		if (!ALLOWED_KEYS.has(key)) {
			errors.push(
				`${sourceLabel}: 不支持的字段 "${key}"，仅允许填写 name（昵称，必填）、url（链接，必填）、avatar（头像图床链接，非必填）`,
			);
		}
	}

	let name = "";
	if (typeof raw.name !== "string") {
		errors.push(`${sourceLabel}: 缺少必填字段 "name"（昵称，字符串）`);
	} else {
		name = raw.name.trim();
		const nameLength = Array.from(name).length;
		if (nameLength === 0) {
			errors.push(`${sourceLabel}: 必填字段 "name"（昵称）不能为空`);
		} else if (nameLength > MAX_NAME_LENGTH) {
			errors.push(
				`${sourceLabel}: "name"（昵称）长度不能超过 ${MAX_NAME_LENGTH} 个字符`,
			);
		}
	}

	let url = "";
	if (raw.url === undefined || raw.url === null) {
		errors.push(`${sourceLabel}: 缺少必填字段 "url"（链接）`);
	} else {
		const urlResult = validateHttpUrl(
			raw.url,
			"url",
			MAX_URL_LENGTH,
			sourceLabel,
		);
		if (urlResult.error) {
			errors.push(urlResult.error);
		} else if (urlResult.value) {
			url = urlResult.value;
		}
	}

	let avatar = "";
	if (raw.avatar !== undefined && raw.avatar !== null) {
		if (typeof raw.avatar !== "string") {
			errors.push(
				`${sourceLabel}: 非必填字段 "avatar"（头像图床链接）必须是字符串，留空可填 "" 或省略该字段`,
			);
		} else if (raw.avatar.trim() !== "") {
			const avatarResult = validateHttpUrl(
				raw.avatar,
				"avatar",
				MAX_AVATAR_LENGTH,
				sourceLabel,
			);
			if (avatarResult.error) {
				errors.push(avatarResult.error);
			} else if (avatarResult.value) {
				avatar = avatarResult.value;
			}
		}
	}

	if (errors.length > 0) {
		return { errors };
	}

	return {
		entry: {
			name,
			url,
			avatar,
		},
		errors: [],
	};
}

export function validateFriendsDirectory(
	friendsDir?: string,
): FriendsValidationResult {
	const targetDir = friendsDir
		? path.resolve(friendsDir)
		: resolveDefaultFriendsDir();

	if (!fs.existsSync(targetDir)) {
		return {
			friends: [],
			errors: [`friends 目录不存在: ${targetDir}`],
		};
	}

	const entries = fs
		.readdirSync(targetDir, { withFileTypes: true })
		.sort((a, b) => a.name.localeCompare(b.name));

	const errors: string[] = [];
	const friends: FriendSubmissionRecord[] = [];
	const seenLowerFilenames = new Map<string, string>();
	const seenUrls = new Map<string, string>();

	for (const dirent of entries) {
		const entryName = dirent.name;
		const sourceLabel = `friends/${entryName}`;

		if (dirent.isFile() && IGNORED_FILES.has(entryName)) {
			continue;
		}

		if (dirent.isDirectory()) {
			errors.push(
				`${sourceLabel}: 不支持子目录，请直接在 friends/ 目录下创建 <id>.json 文件`,
			);
			continue;
		}

		if (!dirent.isFile()) {
			errors.push(`${sourceLabel}: 仅支持普通的 .json 文件`);
			continue;
		}

		if (!FILENAME_PATTERN.test(entryName)) {
			errors.push(
				`${sourceLabel}: 文件名不合法，仅允许英文字母、数字、连字符(-)和下划线(_)，且以 .json 结尾（例如 zhangsan.json）`,
			);
			continue;
		}

		const lowerFilename = entryName.toLowerCase();
		const existingFilename = seenLowerFilenames.get(lowerFilename);
		if (existingFilename) {
			errors.push(
				`${sourceLabel}: 与 friends/${existingFilename} 文件名大小写冲突，请更换文件名`,
			);
			continue;
		}
		seenLowerFilenames.set(lowerFilename, entryName);

		const filePath = path.join(targetDir, entryName);
		let rawContent: string;
		try {
			rawContent = fs.readFileSync(filePath, "utf8").replace(/^\uFEFF/, "");
		} catch (error) {
			const message = error instanceof Error ? error.message : String(error);
			errors.push(`${sourceLabel}: 读取文件失败 (${message})`);
			continue;
		}

		let parsedJson: unknown;
		try {
			parsedJson = JSON.parse(rawContent);
		} catch (error) {
			const message = error instanceof Error ? error.message : String(error);
			errors.push(`${sourceLabel}: JSON 语法错误 (${message})`);
			continue;
		}

		const validation = validateFriendSubmission(parsedJson, sourceLabel);
		if (validation.errors.length > 0 || !validation.entry) {
			errors.push(...validation.errors);
			continue;
		}

		const normalizedUrl = normalizeFriendUrl(validation.entry.url);
		const duplicateFile = seenUrls.get(normalizedUrl);
		if (duplicateFile) {
			errors.push(
				`${sourceLabel}: 链接 "${validation.entry.url}" 与 ${duplicateFile} 重复，请勿重复提交同一站点`,
			);
			continue;
		}
		seenUrls.set(normalizedUrl, sourceLabel);

		friends.push({
			id: entryName.replace(/\.json$/i, ""),
			file: sourceLabel,
			name: validation.entry.name,
			url: validation.entry.url,
			avatar: validation.entry.avatar || "",
		});
	}

	friends.sort((a, b) => {
		const byName = a.name.localeCompare(b.name, "zh-CN", {
			sensitivity: "base",
		});
		if (byName !== 0) return byName;
		return a.id.localeCompare(b.id, "en", { sensitivity: "base" });
	});

	return { friends, errors };
}

function shuffleFriends(items: FriendLink[]): FriendLink[] {
	const result = [...items];
	for (let i = result.length - 1; i > 0; i--) {
		const j = Math.floor(Math.random() * (i + 1));
		[result[i], result[j]] = [result[j], result[i]];
	}
	return result;
}

export function loadFriendLinks(
	friendsDir?: string,
	manualFriends: FriendLink[] = [],
	randomizeSort = false,
): FriendLink[] {
	const { friends, errors } = validateFriendsDirectory(friendsDir);
	if (errors.length > 0) {
		throw new Error(`友链数据校验失败:\n- ${errors.join("\n- ")}`);
	}

	const submissionLinks: FriendLink[] = friends.map((item) => ({
		title: item.name,
		imgurl: item.avatar,
		desc: "",
		siteurl: item.url,
		tags: [],
		weight: 0,
		enabled: true,
	}));

	const seenUrls = new Set(
		submissionLinks.map((item) => normalizeFriendUrl(item.siteurl)),
	);
	const enabledManual = manualFriends
		.filter(
			(item) => item.enabled && !seenUrls.has(normalizeFriendUrl(item.siteurl)),
		)
		.sort((a, b) => b.weight - a.weight);

	const merged = [...enabledManual, ...submissionLinks];
	return randomizeSort ? shuffleFriends(merged) : merged;
}
