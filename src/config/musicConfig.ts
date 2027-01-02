import type { MusicPlayerConfig } from "../types/musicConfig";
import { musicTracks } from "./musicTracks";

export const musicPlayerConfig: MusicPlayerConfig = {
	showInNavbar: true,
	showInSidebar: false,
	mode: "local",
	volume: 0.7,
	playMode: "random",
	showLyrics: false,
	local: {
		playlist: musicTracks,
	},
};
