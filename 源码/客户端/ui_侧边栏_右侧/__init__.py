'右侧栏。装配、标签、视图、状态、壳与约定'
lazy from . import 装配
lazy from . import 壳
lazy from . import 标签
lazy from . import 视图
lazy from . import 状态
lazy from . import 约定
lazy from . import 异常
lazy from .装配.应用 import 侧边栏右侧界面插件
lazy from .装配 import 服务
lazy from .标签 import 标签注册表,标签域,标签清单,标签信息
lazy from .视图 import 会话视图,会话视图集,焦点,快捷键
lazy from .状态 import 存储
lazy from .状态.存储 import 页签变了
lazy from .标签.标签信息 import 快捷键变了
lazy from .约定.槽位 import 席名右侧签正文,席名右侧签标题

__all__=[
    '装配','壳','标签','视图','状态','约定','异常',
    '侧边栏右侧界面插件',
    '服务',
    '标签注册表','标签域','标签清单','标签信息',
    '会话视图','会话视图集','焦点','快捷键',
    '存储','页签变了','快捷键变了',
    '席名右侧签正文','席名右侧签标题',
]

default=侧边栏右侧界面插件
