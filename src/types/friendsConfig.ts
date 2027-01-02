// 友链提交数据结构（对应仓库根目录 friends/*.json）
export type FriendSubmission = {
	name: string; // 昵称（必填）
	url: string; // 链接（必填）
	avatar?: string; // 头像图床链接（非必填）
};

// 友链展示配置
export type FriendLink = {
	title: string; // 友链标题 / 昵称
	imgurl?: string; // 头像图片URL（非必填）
	desc?: string; // 友链描述（可选）
	siteurl: string; // 友链地址
	tags?: string[]; // 标签数组
	weight: number; // 权重，数字越大排序越靠前
	enabled: boolean; // 是否启用
};

export type FriendsPageConfig = {
	title?: string; // 页面标题，留空则使用 i18n 中的翻译
	description?: string; // 页面描述，留空则使用 i18n 中的翻译
	prUrl?: string; // 友链标题下方描述文字跳转的仓库 PR 链接
	guideUrl?: string; // 友链填写指南（friends/README.md）链接
	guideText?: string; // 友链填写指南链接文字
	showCustomContent?: boolean; // 是否显示自定义内容（friends.mdx）
	showComment?: boolean; // 是否显示评论区，默认 true
	randomizeSort?: boolean; // 是否打乱排序，如果为 true，将忽略默认排序，随机排序
};
