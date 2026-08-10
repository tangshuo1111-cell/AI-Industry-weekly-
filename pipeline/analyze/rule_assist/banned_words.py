BANNED = ["赋能", "重塑", "演进", "底座", "范式", "生态", "闭环", "标志着", "正在走向"]
JUDGMENT_IN_UNDERSTANDING = ["标志着", "说明行业", "正在演进", "未来将会", "值得关注", "意味着"]


def find_banned(text: str):
    return [w for w in BANNED if w in (text or "")]


def find_judgment(text: str):
    return [w for w in JUDGMENT_IN_UNDERSTANDING if w in (text or "")]
