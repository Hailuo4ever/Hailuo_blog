import path from "node:path";
import { fileURLToPath } from "node:url";
import { validateFriendsDirectory } from "../src/utils/friends-loader.ts";

const defaultFriendsDir = path.resolve(
	fileURLToPath(new URL("../friends", import.meta.url)),
);

export function runValidateFriends(friendsDir = defaultFriendsDir) {
	const result = validateFriendsDirectory(friendsDir);
	if (result.errors.length > 0) {
		throw new Error(result.errors.join("\n"));
	}
	return result;
}

if (
	process.argv[1] &&
	path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
) {
	const targetDir = process.argv[2]
		? path.resolve(process.argv[2])
		: defaultFriendsDir;
	try {
		const { friends } = runValidateFriends(targetDir);
		console.log(
			`[verify-friends] Validated ${friends.length} friend link(s) successfully.`,
		);
	} catch (error) {
		const message = error instanceof Error ? error.message : String(error);
		console.error(
			`[verify-friends] Friend link validation failed:\n${message}`,
		);
		process.exitCode = 1;
	}
}
