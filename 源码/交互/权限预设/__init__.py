'盖在沙盒模式和审批策略上的权限预设。预设层只负责把两个旋钮写成同一档，自己不拦截命令'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...配置.配置 import 设置段工具,设置命名空间工具,设置段钩子
lazy from ...沙盒.沙盒策略 import 沙盒模式工具
lazy from ...会话.会话投影 import 投影定义
lazy from ..用户审批 import 审批日志工具
lazy from . import 异常
lazy from .异常 import 权限预设错误
lazy from ...交互.命令 import 命令成功结果,命令失败结果,命令输入
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
    from ...内核.作用域 import 作用域载体
    from ...交互.命令 import 命令调用

__all__=[
    '权限预设插件','权限预设错误','权限目录','预设选项','权限预设配置',
]

################################ 固定值 ################################
自定义预设='custom'
自动预设='auto'
权限设置命名空间=设置命名空间工具.设置命名空间('permission')
默认预设表={
    'workspace-write':{
        'sandbox':'workspace-write',
        'approval':'ask',
        'name':'workspace-write',
        'description':'可在工作区和允许的临时目录内写入；更宽的重试需要审批。',
    },
    'danger-full-access':{
        'sandbox':'danger-full-access',
        'approval':'never',
        'name':'danger-full-access',
        'description':'完整文件访问，没有审批提示。',
    },
}
class 权限预设配置(BaseModel):
    '部署默认预设。defaultPreset 可以不给，presets 走设置段'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    默认预设:str|None=Field(None,alias='defaultPreset',description='新会话默认档的预设名')
################################ 预设表 ################################
@数据类(frozen=True)
class 预设规格:
    '一档预设写下的两个旋钮，以及可选的界面名称与说明'
    沙盒:str
    审批:str
    名称:str|None=None
    说明:str|None=None

    @classmethod
    def 从原始(类,原始:dict)->预设规格:
        '从部署配置的一档收成规格。两个可选键缺席时是 None'
        return 类(
            原始['sandbox'],
            原始['approval'],
            原始['name'] if 'name' in 原始 else None,
            原始['description'] if 'description' in 原始 else None,
        )

    def 对上(自身,沙盒:str,审批:str)->bool:
        '两个旋钮都相同才算这一档'
        return 自身.沙盒==沙盒 and 自身.审批==审批

@数据类(frozen=True)
class 预设项:
    '预设表的一行：表键与它写下的规格'
    名称:str
    规格:预设规格

@数据类(frozen=True)
class 预设表:
    '部署配置的整张预设表。条目顺序就是菜单顺序'
    条目:tuple

    @classmethod
    def 从原始(类,原始表:dict)->预设表:
        '入口一次收下整张表，保留配置里的声明顺序'
        条目=[]
        for 名称 in 原始表:
            条目.append(预设项(名称,预设规格.从原始(原始表[名称])))
        return 类(tuple(条目))

    def 查找规格(自身,预设名:str)->预设规格|None:
        '表里的一档，没有则为 None'
        for 项 in 自身.条目:
            if 项.名称==预设名:
                return 项.规格
        return None

    def 查找首个匹配档名(自身,沙盒:str,审批:str)->str|None:
        '按表序第一档对上的表键，都对不上则为 None'
        for 项 in 自身.条目:
            if 项.规格.对上(沙盒,审批):
                return 项.名称
        return None

################################ 旋钮状态 ################################
@数据类(frozen=True)
class 旋钮状态:
    '三个旋钮的覆盖值。None 表示日志里还没覆盖，读取时按部署默认算'
    预设:str|None=None
    沙盒:str|None=None
    审批:str|None=None

    @classmethod
    def 从检查点(类,检查点:dict)->旋钮状态:
        '从投影检查点还原。检查点随投影缓存落盘，所以按键读'
        return 类(检查点['preset'],检查点['sandbox'],检查点['approval'])

    @classmethod
    def 从日志(类,事件列表:object)->旋钮状态:
        '把整份日志收成三个覆盖值。没有日志就是三个都没覆盖'
        状态=类()
        if 事件列表 is None:
            return 状态
        for 事件 in 事件列表:
            状态=状态.吸收(事件)
        return 状态

    @staticmethod
    def 折叠(检查点:dict,事件:会话事件)->dict:
        '投影用的单事件转移。跟权限无关的事件原样交回同一个检查点'
        状态=旋钮状态.从检查点(检查点)
        下一=状态.吸收(事件)
        #注册表按 is 判断状态变没变，无关事件必须交回原检查点
        return 检查点 if 下一 is 状态 else 下一.转字典()

    def 吸收(自身,事件:会话事件)->旋钮状态:
        '按事件种类算出下一状态；这一条不动任何一个旋钮时交回自身'
        种类=事件.类型
        if 种类=='permission/preset':
            return 旋钮状态(事件.数据['preset'],自身.沙盒,自身.审批)
        if 种类=='sandbox/mode':
            return 旋钮状态(自身.预设,事件.数据['mode'],自身.审批)
        if 种类=='approval/policy':
            return 旋钮状态(自身.预设,自身.沙盒,事件.数据['policy'])
        return 自身

    def 转字典(自身)->dict:
        '交回落盘与投影都认的三个键'
        return {'preset':自身.预设,'sandbox':自身.沙盒,'approval':自身.审批}

    def 生效沙盒(自身,部署默认:str)->str:
        '日志覆盖优先，没有覆盖就用部署默认'
        return 部署默认 if 自身.沙盒 is None else 自身.沙盒

    def 生效审批(自身,配置默认:str)->str:
        '日志覆盖优先，没有覆盖就用配置里的策略'
        return 配置默认 if 自身.审批 is None else 自身.审批

################################ 当前档 ################################
@数据类(frozen=True)
class 可用档:
    '两个旋钮对上了表里的一档，或对上了在线的实验档。它可以当切换目标'
    名称:str

@数据类(frozen=True)
class 自定义档:
    '两个旋钮对不上任何一档，也不是在线的实验档。它只用来显示当前值，不能当切换目标'
    名称:str=自定义预设

@数据类(frozen=True)
class 预设选项:
    '给界面的一条预设选项'
    值:str
    名称:str
    说明:str|None=None

    def 转字典(自身)->dict:
        '浏览器边界的选项字典'
        结果={'value':自身.值,'name':自身.名称}
        if 自身.说明 is not None:
            结果['description']=自身.说明
        return 结果

@数据类(frozen=True)
class 权限目录:
    '当前进程能切到的预设目录'
    选项:tuple

    def 转字典(自身)->dict:
        '浏览器边界的目录字典'
        return {'options':[一项.转字典() for 一项 in 自身.选项]}

################################ 服务 ################################
class 权限预设插件(服务):
    '部署上的预设表和写入路径。两个旋钮对不上任何一档时，当前值是 custom'
    Config=权限预设配置
    依赖=['shell','approval','sessions']
    def __init__(自身,ctx:上下文,配置:权限预设配置):
        '以 permissionPresets 名安装。没有沙盒的执行器不能挂这个插件'
        #custom 与 auto 是保留名，执行器还必须带沙箱
        super().__init__(ctx,'permissionPresets')
        原始表=None
        自身.部署表=预设表.从原始(默认预设表 if 原始表 is None else 原始表)
        自身.自动准入=None
        if 自身.部署表.查找规格(自定义预设) is not None:
            raise 权限预设错误(
                f'permission: "{自定义预设}" 保留给派生出来的“不是预设”状态，不能用作表项名称')
        if 自身.部署表.查找规格(自动预设) is not None:
            raise 权限预设错误(
                f'permission: "{自动预设}" 是保留名，不能用作已配置预设的名称')
        if 自身.ctx.shell.沙箱模式 is None:
            raise 权限预设错误(
                'permission: 挂载的 bash 执行器不提供沙箱限制（没有 sandboxMode）— '
                '预设自带沙箱模式，把它组合到无限制执行器上属于配置错误')
        #默认档必须解析得了，并写进 permission 设置段
        推导默认=自身.派生(旋钮状态())
        显式默认=配置.默认预设
        默认预设名=推导默认.名称 if 显式默认 is None else 显式默认
        if 默认预设名==自定义预设:
            raise 权限预设错误(
                'permission: 组合出的沙箱与审批默认值对不上任何预设；请显式配置 defaultPreset')
        自身.解析(默认预设名)
        基础设置={'defaultPreset':默认预设名}

        def 获取基础设置()->dict:
            '没有设置服务时，新会话用的默认档'
            return 基础设置

        自身.默认设置源=获取基础设置
        预设名集=frozenset(项.名称 for 项 in 自身.部署表.条目)
        预设描述表={项.名称:(项.规格.名称 if 项.规格.名称 is not None else '') for 项 in 自身.部署表.条目}

        class 权限设置(BaseModel):
            '权限设置段：默认档必须来自运行时部署表'
            model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
            默认预设:str=Field(
                alias='defaultPreset',description='新会话用的默认权限档',
                json_schema_extra={'enum':sorted(预设名集),'enumDescriptions':预设描述表})

            @field_validator('默认预设')
            @classmethod
            def 核对预设(类,待验:str)->str:
                '选项来自运行时部署表，按名查'
                if 待验 not in 预设名集:
                    raise ValueError(f'defaultPreset 必须是已配置的预设之一，收到 {待验!r}')
                return 待验

        def 设源(当前:可调用):
            '设置服务上线或卸下时换默认档的读取源'
            自身.默认设置源=当前

        def 忽略设置变更():
            '默认档每次读取时现算，设置变化不需要额外动作'
            return None

        设置段工具.安装设置段(ctx,权限设置命名空间,权限设置,基础设置,设置段钩子(设源,忽略设置变更))

        #已有会话和新会话都钉上初始权限
        def 会话已创建(派发对象:作用域载体,会话:会话):
            '新会话钉上初始权限。第一参是作用域载体'
            自身.钉初始权限(会话)

        ctx.监听('session/created',会话已创建)
        for 会话 in ctx.sessions.列出():
            自身.钉初始权限(会话)

        #三个旋钮收成 permissions 投影里的当前预设
        def 投影初态()->dict:
            '空日志：三个旋钮都没有覆盖'
            return 旋钮状态().转字典()

        def 投影视图(状态:dict)->dict:
            '线上值只有当前预设'
            return {'currentValue':自身.派生(旋钮状态.从检查点(状态)).名称}

        def 投影安装(投影上下文:上下文,*位置参数:object):
            '登记 permissions 投影单元'
            投影上下文.sessionProjections.登记(投影定义(
                'permissions',1,None,投影初态,旋钮状态.折叠,
            ))

        ctx.依赖启动(['sessionProjections'],投影安装)

        #permission 命令报告当前档，或按参数切换
        def 命令安装(命令上下文:上下文,*位置参数:object):
            '登记 /permission 命令'

            def 处理(调用:命令调用)->命令成功结果|命令失败结果:
                '空参数报告当前预设，否则切到这一档'
                智能体=调用.智能体
                原文=调用.原文
                if 原文 is None:
                    原文=''
                预设名=原文.strip()
                可切换=', '.join(自身.名表)
                if 预设名=='':
                    当前=自身.当前(智能体.session.events)
                    return 命令成功结果(f'当前预设 {当前}（可用：{可切换}）')
                if 预设名 not in 自身.名表:
                    提示=f'未知预设 "{预设名}"（可用：{可切换}）'
                    return 命令失败结果(提示)

                def 写入审批(策略:str):
                    '经审批服务改这个智能体的策略，让切换句进模型输入'
                    自身.ctx.approval.设策略(智能体,策略)

                自身.应用(智能体.session,预设名,写入审批)
                return 命令成功结果(f'预设 {预设名}')

            命令上下文.commands.登记(
                名称='permission',
                说明='切换权限预设（沙箱模式与审批策略）',
                处理=处理,
                定义标识='@deepseek-ai/dsh-permission-presets',
                输入=命令输入('<preset>'),
            )

        ctx.依赖启动(['commands'],命令安装)

    @property
    def 名表(自身)->tuple:
        '配置表的声明顺序。Auto 在线时排在最后'
        名列表=[项.名称 for 项 in 自身.部署表.条目]
        if 自身.自动准入 is not None:
            名列表.append(自动预设)
        return tuple(名列表)

    def 目录(自身)->权限目录:
        '当前进程能切到的预设，给会话界面用'
        return 权限目录(tuple(自身.选项于(预设名) for 预设名 in 自身.名表))

    def 登记自动(自身,准入:可调用)->object:
        '在调用方的生命周期里挂上 Auto。重复登记拒绝'
        def 安装()->可调用:
            '占住 Auto 这一档，拆除时让出来'
            if 自身.自动准入 is not None:
                raise 权限预设错误('permission: 预设 "auto" 已经登记过了')
            自身.自动准入=准入
            自身.发出目录已变()

            def 拆除():
                '让出 Auto 并通知目录变了'
                自身.自动准入=None
                自身.发出目录已变()

            return 拆除
        return 自身.ctx.副作用(安装,'permissionPresets.registerAuto()')

    @property
    def 默认预设(自身)->str:
        '以后新建会话用的预设'
        return 自身.默认设置源()['defaultPreset']

    def 当前(自身,事件列表:object)->str:
        '这份日志现在对上的预设名'
        return 自身.派生(旋钮状态.从日志(事件列表)).名称

    def 派生(自身,状态:旋钮状态)->可用档|自定义档:
        '先保住仍对得上的上次选择，再按表序取第一档，都不中就是 custom'
        沙盒=状态.生效沙盒(自身.ctx.shell.沙箱模式)
        审批=状态.生效审批(自身.ctx.approval.读取配置审批())
        上次=状态.预设
        if 上次 is not None:
            规格=自身.规格于(上次)
            if 规格 is not None and 规格.对上(沙盒,审批):
                #auto 不写预设表，只有集成在线时规格才取得到
                return 可用档(上次)
        命中=自身.部署表.查找首个匹配档名(沙盒,审批)
        if 命中 is None:
            return 自定义档()
        return 可用档(命中)

    def 解析(自身,预设名:str)->预设规格:
        '按名字取旋钮捆。不在表里，Auto 也不在线，就抛错'
        规格=自身.规格于(预设名)
        if 规格 is None:
            已知=', '.join(自身.名表)
            raise 权限预设错误(f'permission: 未知预设 "{预设名}"（已知：{已知}）')
        return 规格

    def 选项于(自身,预设名:str)->预设选项:
        '一条给界面的选项。custom 用固定文案，不进可切换表'
        if 预设名==自定义预设:
            return 预设选项(自定义预设,'自定义','当前沙箱与审批设置不匹配任何预设。')
        规格=自身.解析(预设名)
        展示=预设名 if 规格.名称 is None else 规格.名称
        return 预设选项(预设名,展示,规格.说明)

    def 设(自身,会话:会话,预设名:str):
        '初始化路径：审批只写事件，不往模型输入里插切换句'
        def 写入审批(策略:str):
            '审批只落事件，不惊动模型'
            审批日志工具.设审批策略(会话,策略)
        自身.应用(会话,预设名,写入审批)

    def 应用(自身,会话:会话,预设名:str,设审批:可调用):
        '先写预设选择，再按调用方给的写入器改已经变化的旋钮。重选当前档什么都不追加'
        规格=自身.解析(预设名)
        if 预设名==自动预设 and 自身.自动准入 is not None:
            自身.自动准入()
        状态=旋钮状态.从日志(会话.events)
        当前=自身.派生(状态).名称
        生效沙盒=状态.生效沙盒(自身.ctx.shell.沙箱模式)
        生效审批=状态.生效审批(自身.ctx.approval.读取配置审批())
        if 当前!=预设名:
            会话.追加('permission/preset',{'preset':预设名})
        if 规格.沙盒!=生效沙盒:
            沙盒模式工具.设沙盒模式(会话,规格.沙盒)
        if 规格.审批!=生效审批:
            设审批(规格.审批)

    def 钉初始权限(自身,会话:会话):
        '发布前补上缺的预设、沙盒和审批。已有事实的会话只补缺的那几条'
        事件列表=会话.events
        状态=旋钮状态.从日志(事件列表)
        #恢复 auto 时，集成必须还在线
        if 状态.预设==自动预设:
            if 自身.自动准入 is None:
                raise 权限预设错误('permission: 没有活跃的集成，无法恢复预设 "auto"')
            自身.自动准入()
        #构造期已经播种过的会话不再补默认档
        已播种=False
        for 事件 in 事件列表:
            if 事件.类型=='session/end-seed':
                已播种=True
                break
        if 状态.预设 is None and 状态.沙盒 is None and 状态.审批 is None and not 已播种:
            预设名=自身.默认预设
            规格=自身.解析(预设名)
            会话.追加('permission/preset',{'preset':预设名})
            沙盒模式工具.设沙盒模式(会话,规格.沙盒)
            审批日志工具.设审批策略(会话,规格.审批)
            return
        #对得上某一档时补记预设，沙盒和审批缺了才写
        派生结果=自身.派生(状态)
        if isinstance(派生结果,可用档):
            if 状态.预设 is None:
                会话.追加('permission/preset',{'preset':派生结果.名称})
        elif not isinstance(派生结果,自定义档):
            raise 权限预设错误('permission: 派生出的当前档不属于已知变体')
        if 状态.沙盒 is None:
            沙盒模式工具.设沙盒模式(会话,自身.ctx.shell.沙箱模式)
        if 状态.审批 is None:
            审批日志工具.设审批策略(会话,自身.ctx.approval.读取配置审批())

    def 发出目录已变(自身):
        '目录变了。订阅者自己再读一遍完整目录'
        自身.ctx.广播('permission-presets/catalog-changed')

    def 规格于(自身,预设名:str)->预设规格|None:
        '表里的档，或当前在线的 Auto。都不是则是 None'
        规格=自身.部署表.查找规格(预设名)
        if 规格 is not None:
            return 规格
        if 预设名==自动预设 and 自身.自动准入 is not None:
            #Auto 的固定捆：全权限且不弹审批。落盘的 auto 身份也按 never 对上
            return 预设规格('danger-full-access','never')
        return None

default=权限预设插件
