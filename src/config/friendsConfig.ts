import type { FriendLink, FriendsPageConfig } from "../types/friendsConfig";

// 友链数据统一存放在仓库根目录的 friends/*.json 中，支持所有人通过 GitHub PR 提交
// 填写规范与示例请见 friends/README.md

// 友链页面配置
export const friendsPageConfig: FriendsPageConfig = {
	// 页面标题，如果留空则使用 i18n 中的翻译
	title: "",

	// 页面描述文本（显示在「友链」标题下方），如果留空则使用 i18n 中的翻译
	description: "欢迎大家来填友链！",

	// 友链标题下方描述文字跳转的仓库 PR 链接
	prUrl: "https://github.com/Hailuo4ever/Hailuo_blog/pulls",

	// 友链填写指南链接（显示在欢迎语旁边）
	guideUrl:
		"https://github.com/Hailuo4ever/Hailuo_blog/blob/master/friends/README.md",
	guideText: "填写指南",

	// 是否显示底部自定义内容（friends.mdx 中的内容）
	showCustomContent: false,

	// 是否显示评论区，需要先在commentConfig.ts启用评论系统
	showComment: false,

	// 是否开启随机排序配置，如果开启，就会忽略默认排序，构建时进行一次随机排序
	randomizeSort: false,
};

// 可选的手动配置入口；公开接受 PR 的友链请添加到仓库根目录 friends/*.json
export const friendsConfig: FriendLink[] = [];

// 获取手动配置中启用的友链并进行排序
export const getEnabledFriends = (): FriendLink[] => {
	const friends = friendsConfig.filter((friend) => friend.enabled);

	if (friendsPageConfig.randomizeSort) {
		return [...friends].sort(() => Math.random() - 0.5);
	}

	return [...friends].sort((a, b) => b.weight - a.weight);
};
