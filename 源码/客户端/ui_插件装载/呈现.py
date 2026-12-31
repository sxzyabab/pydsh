'插件管理的显示句：本地化文本、注册表、包与行的展示，以及拒绝与重启的句子'
from __future__ import annotations
lazy import urllib.parse
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.值 import 解析数据类,字段,任意json

__all__=[
    '本地化值','本地化文本','元信息','注册表展示','包展示','行展示','管理错误','重启说明',
]

官方npm主机='registry.npmjs.org'

#拒码对应的中文句。操作错误与不兼容由各自的分支先说，其余码各一句
拒码句=frozendict({
    'management-required':'插件管理所需，不能停用或卸载',
    'unaddressable':'当前 profile 的 patch 无法唯一定位这一项',
    'unknown-plugin':'找不到该插件',
    'invalid-spec':'请输入有效的包名或地址',
    'already-installed':'这个包已经安装；要安装其他版本，请先卸载它',
    'ambiguous-install':'无法从依赖变更中确定安装了哪一个包',
    'not-bundle':'这个包没有声明组合包，不能作为插件管理',
    'not-removable':'这个包不属于当前 profile，或者是插件管理所需的组件',
    'stop-profile':'这个 profile 没有启用 HMR，正在使用的包要停止后用 dsh plugin 卸载',
    'bundle-in-use':'其他配置仍在使用这个组合包的组件，请先停用它们',
    'stale-approval':'待允许的安装脚本列表已变化，请重新安装以刷新',
})

#重启原因的中文句。Host 没给原因时仍要求重启
重启原因句=frozendict({
    'no-hmr':'这个 profile 只在启动时应用更改。',
    'package-moved':'已安装的插件包解析到了另一个目录，或者更改替换了 DSH 安装自带的包。从其他位置安装前请先卸载。',
    'host-module':'更改涉及 DSH 自身已加载的模块。',
    'unmanaged-plugin':'更改涉及一个不受插件列表管理的插件。',
    'module-comparison':'DSH 无法将已加载的插件与磁盘上的文件进行比较。',
})


@数据类(frozen=True)
class 本地化值:
    'Host 给的多语言文本。按语言收成元组，单语言时语言为空串'
    条目:tuple=()

    @classmethod
    def 从(类,值:object)->本地化值|None:
        '字符串收成单语言，字典收成按语言排好的元组，其余当作没有'
        if isinstance(值,str):
            return 类(条目=(('',值),))
        if isinstance(值,dict):
            条目=tuple((str(语言),文本) for 语言,文本 in 值.items() if isinstance(文本,str))
            if len(条目)==0:
                return None
            return 类(条目=条目)
        return None

    def 成原值(自身)->object:
        '交回 Host 原来的形状，供本地化回调解析'
        if len(自身.条目)==1 and 自身.条目[0][0]=='':
            return 自身.条目[0][1]
        return dict(自身.条目)


class 本地化文本:
    'Host 给的本地化回调。本页只读中文'

    @staticmethod
    def 取(文本:object)->str:
        '本地化对象取 zh。字符串原样。不读英文'
        if isinstance(文本,str):
            return 文本
        if isinstance(文本,dict) and isinstance(文本.get('zh'),str):
            return 文本['zh']
        return ''


@数据类(frozen=True)
class 元信息:
    '一个包或一行的展示元数据：标题、说明、图标，或读取失败的那句诊断'
    标题:本地化值|None=None
    说明:本地化值|None=None
    图标:str|None=None
    错误:str|None=None

    @classmethod
    def 从宿主(类,值:object)->元信息|None:
        'Host 的展示元数据记录。缺席即没有'
        if 值 is None:
            return None
        return 类(
            标题=本地化值.从(值.get('title')),
            说明=本地化值.从(值.get('description')),
            图标=值.get('icon'),
            错误=值.get('error'),
        )

    def 展示(自身,回退标题:str,解析文本:可调用)->tuple:
        '标题与说明。没有标题时用回退；解析出空串的说明当作没有'
        标题=回退标题
        if 自身.标题 is not None:
            中文=解析文本(自身.标题.成原值())
            if 中文!='':
                标题=中文
        说明=None
        if 自身.说明 is not None:
            中文=解析文本(自身.说明.成原值())
            if 中文!='':
                说明=中文
        return 标题,说明


@数据类(frozen=True)
class 注册表展示:
    '一个安装源的显示名与主机。官方源与已知镜像按名，其余按主机'
    名称:str
    主机:str

    @classmethod
    def 从(类,注册表:object,已解析:object)->注册表展示:
        '注册表为 None 时指 pnpm 自己配置的那份；已解析缺席时只剩默认名'
        网址=已解析 if 注册表 is None else 注册表
        if 网址 is None:
            return 类(名称='默认安装源',主机=官方npm主机)
        try:
            解析=urllib.parse.urlparse(网址)
            主机=解析.hostname or 网址
            if 解析.port is not None:
                主机=主机+':'+str(解析.port)
        except ValueError:
            主机=网址
        if 主机==官方npm主机:
            名称='npm 官方源'
        elif 主机=='registry.npmmirror.com':
            名称='中国大陆镜像源'
        else:
            名称=主机
        return 类(名称=名称,主机=主机)


@数据类(frozen=True)
class 包展示:
    '一个组合包的显示名、说明，以及是否实验包。技术名不变'
    标题:str
    说明:str|None
    实验:bool


@数据类(frozen=True)
class 行展示:
    '一行的显示名和说明'
    标题:str
    说明:str|None


@解析数据类(错误=ValueError)
class 管理错误:
    'Host 拒绝一次插件管理的理由：稳定码、可选诊断与不兼容点名的包'
    码:str=字段(键名='code')
    诊断:str|None=字段(键名='diagnostic',默认值=None)
    不兼容:tuple[任意json,...]=字段(键名='incompatible',默认值=())

    @classmethod
    def 从字典(类,值:dict)->管理错误:
        'Host 应答里的错误记录。不兼容点名的包原样收成元组，多余键不读'
        return 类.解析({
            'code':值['code'],
            'diagnostic':值.get('diagnostic'),
            'incompatible':[] if 值.get('incompatible') is None else list(值['incompatible']),
        })

    def 说明(自身,安装中:bool=False)->str:
        '拒码对应的中文句。不兼容逐包点名，安装中与已装上的补救不同'
        if 自身.码=='incompatible-version':
            return 自身.不兼容说明(安装中)
        if 自身.码=='operation-error':
            if 自身.诊断 is None or 自身.诊断=='':
                return 'Host 报告了一个错误'
            return 自身.诊断
        if 自身.码 not in 拒码句:
            raise KeyError(自身.码)
        return 拒码句[自身.码]

    def 不兼容说明(自身,安装中:bool)->str:
        '逐包点名它要求什么，再给一句补救'
        if len(自身.不兼容)==0:
            句列=['这个插件与当前 DSH 版本不兼容，运行它可能导致崩溃或数据丢失。']
        else:
            句列=[]
            for 插件 in 自身.不兼容:
                要求=[]
                for 名,范围 in 插件['requirements'].items():
                    要求.append(名+' '+范围)
                句列.append(
                    f"{插件['name']}@{插件['version']} 与 DSH {插件['runtimeVersion']} 不兼容"
                    f"（要求 {', '.join(要求)}），运行它可能导致崩溃或数据丢失。")
        补救='请安装与当前 DSH 兼容的插件版本。' if 安装中 else '请卸载后重新安装与当前 DSH 兼容的版本。'
        return ''.join(句列+[补救])


class 重启说明:
    '更改要等下次启动才生效的两句'

    @staticmethod
    def 句(键:str,原因:object)->str:
        '重启提示带上原因。Host 没给原因时仍要求重启'
        if 原因 is None:
            原因句=''
        elif 原因 in 重启原因句:
            原因句=重启原因句[原因]
        else:
            raise KeyError(原因)
        if 键=='restartNotice':
            句='请重启 DSH 使更改生效。'+原因句
        elif 键=='installDoneRestart':
            句='已安装，请重启 DSH 加载它。'+原因句
        else:
            raise KeyError(键)
        return 句.rstrip()
