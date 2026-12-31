lazy from .图标表_导航 import 导航画稿
lazy from .图标表_动作 import 动作画稿
lazy from .图标表_文件代码 import 文件代码画稿
lazy from .图标表_状态提示 import 状态提示画稿
lazy from .图标表_界面偏好 import 界面偏好画稿

__all__=['图标表']#仅中文公开名

# 上游全表按用途分组维护；合并顺序不影响按键查找
图标表=frozendict({#名 → 描述
    **导航画稿,
    **动作画稿,
    **文件代码画稿,
    **状态提示画稿,
    **界面偏好画稿,
})#图标表结束
