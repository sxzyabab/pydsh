'''插件装载的共享状态：导航视图、组合包与行的快照、安装对话框的状态、注册表选择与提示。

Host 应答的记录只在本文件的 从宿主 里读一次，此后包内一律读对象；
出口的成字典/成引用 是唯一回到线协议键名的地方。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类,replace as 换字段
lazy from ...启动.插件装载 import PyPI镜像索引,规范化注册表
lazy from .常量 import 阶段点,短名前缀
lazy from .呈现 import 管理错误,元信息,包展示,行展示,注册表展示,重启说明
lazy from .异常 import 远程应答错误

__all__=[
    '列表视图','更多视图','组合包视图','行视图','条目视图','导航视图',
    '行快照','安装目标','组合包快照','注册表组',
    '运行记录','安装失败','注册表尝试','检查问题','已确认版本','安装主体',
    '官方注册表选择','自填注册表选择','官方选择','注册表读取','安装状态','装载快照',
    '安装请求','取消请求','动作主体',
    '重启用提示','覆盖提示','取消提示','刷新失败提示','安装结果提示','动作失败提示',
    '变化事件','刷新最短秒','注册表工具','服务结果工具',
]

变化事件='plugin-manager/ui-changed'
刷新最短秒=0.4


################################ 导航视图 ################################
#主栏一次只处在一个视图里。打开的是哪个包、哪一行由变体自己带着，
#消费方按类型分支，不再读 kind 字符串

@数据类(frozen=True)
class 列表视图:
    '插件主栏的卡片列表'


@数据类(frozen=True)
class 更多视图:
    '实验性插件的更多列表'


@数据类(frozen=True)
class 组合包视图:
    '一个组合包的页'
    名称:str
    来自更多:bool=False


@数据类(frozen=True)
class 行视图:
    '组合包里一行的配置页'
    名称:str
    行标识:str
    来自更多:bool=False


@数据类(frozen=True)
class 条目视图:
    '官方插件自己的页'
    标识:str


导航视图=列表视图|更多视图|组合包视图|行视图|条目视图


################################ 组合包与行 ################################

@数据类(frozen=True)
class 行快照:
    '组合包补丁声明的一行，连同它此刻的活条目'
    行标识:str
    模块名:str
    启用:bool
    阶段:str|None
    元:元信息|None=None
    入口标识:str|None=None
    只读理由:str|None=None

    @classmethod
    def 从宿主(类,行:dict,活条目:dict|None)->行快照:
        '把补丁声明的一行与它的活条目合成一行快照。没有活条目就是停用且未运行'
        return 类(
            行标识=行['rowId'],
            模块名=行['moduleName'],
            启用=False if 活条目 is None else 活条目.get('enabled') is True,
            阶段=None if 活条目 is None else 活条目.get('fiberPhase'),
            元=元信息.从宿主(行.get('meta')),
            入口标识=行.get('entryId'),
            只读理由=None if 活条目 is None else 活条目.get('readOnlyReason'),
        )

    def 展示(自身,解析文本:可调用)->行展示:
        '行的显示名和说明。没有标题时用完整模块名'
        标题=自身.模块名
        说明=None
        if 自身.元 is not None:
            标题,说明=自身.元.展示(自身.模块名,解析文本)
        return 行展示(标题=标题,说明=说明)

    def 状态点(自身)->str:
        '这一行此刻的状态点。停用或没有阶段时是空闲'
        if 自身.启用 is not True or 自身.阶段 is None:
            return 'idle'
        return 阶段点[自身.阶段]

    def 阶段文(自身)->str:
        '这一行的状态句'
        if 自身.启用 is not True:
            return '已关闭'
        if 自身.阶段 is None:
            return '未运行'
        对照={'pending':'等待依赖','loading':'加载中','active':'运行中','failed':'异常','unloading':'卸载中'}
        if 自身.阶段 not in 对照:
            raise KeyError(自身.阶段)
        return 对照[自身.阶段]

    def 能启停(自身)->bool:
        '没有活入口就没有可点的开关'
        return 自身.入口标识 is not None

    def 成引用(自身)->dict:
        '详情槽看到的一行'
        return {'rowId':自身.行标识,'moduleName':自身.模块名,'enabled':自身.启用}


@数据类(frozen=True)
class 安装目标:
    '目录给出的精确安装目标：pnpm 规格与版本'
    规格:str
    版本:str

    @classmethod
    def 从宿主(类,值:object)->安装目标|None:
        'Host 给的安装目标。缺席即没有'
        if 值 is None:
            return None
        return 类(规格=值['spec'],版本=值['version'])


@数据类(frozen=True)
class 组合包快照:
    '一个组合包此刻的事实：可得性、启停、可移除，以及它声明的行'
    名称:str
    官方:bool
    可得性:str
    已装:bool
    可选:bool
    可移除:bool
    启用:bool
    行表:tuple
    版本:str|None=None
    来源:str|None=None
    元:元信息|None=None
    只读理由:str|None=None
    错误:管理错误|None=None
    安装目标:安装目标|None=None

    @classmethod
    def 从宿主(类,值:dict,活条目表:list)->组合包快照:
        '把 Host 的组合包记录与活插件表合成一份快照'
        行表=[]
        for 行 in 值['rows']:
            活=None
            入口=行.get('entryId')
            if 入口 is not None:
                for 插件项 in 活条目表:
                    if 插件项['entryId']==入口:
                        活=插件项
                        break
            行表.append(行快照.从宿主(行,活))
        return 类(
            名称=值['name'],
            官方=值['official'],
            可得性=值['availability'],
            已装=值['installed'],
            可选=值['optional'],
            可移除=值['removable'],
            启用=值['enabled'],
            行表=tuple(行表),
            版本=值.get('version'),
            来源=值.get('source'),
            元=元信息.从宿主(值.get('meta')),
            只读理由=值.get('readOnlyReason'),
            错误=None if 值.get('error') is None else 管理错误.从字典(值['error']),
            安装目标=安装目标.从宿主(值.get('installTarget')),
        )

    def 展示(自身,解析文本:可调用)->包展示:
        '包的显示名、说明，以及是否实验包。技术名不变'
        标题=自身.名称
        说明=None
        if 自身.元 is not None:
            标题,说明=自身.元.展示(自身.名称,解析文本)
        return 包展示(标题=标题,说明=说明,实验=自身.名称.startswith('@deepseek-ai/dsh-experimental-'))

    def 状态(自身)->str:
        '卡片状态：异常、运行或关闭'
        if 自身.错误 is not None:
            return 'problem'
        if 自身.启用 is True:
            return 'running'
        return 'disabled'

    def 可更新(自身)->bool:
        '已安装且可移除，目录版本或 link 来源和当前不同'
        目标=自身.安装目标
        if 自身.已装 is not True or 自身.可移除 is not True:
            return False
        if 自身.可得性=='installation' or 目标 is None:
            return False
        if 自身.版本!=目标.版本:
            return True
        来源=自身.来源
        是链接=目标.规格.startswith('link:') or (isinstance(来源,str) and 来源.startswith('link:'))
        return 是链接 and 来源!=目标.规格

    def 锁住理由(自身)->str|None:
        'Host 说这一项不能改时的中文句。能改时没有'
        if 自身.只读理由 is None:
            return None
        return 管理错误(码=自身.只读理由).说明()

    def 读不出状态(自身)->bool:
        '启用着却带着错误，读不出它此刻的状态'
        return 自身.启用 is not True and 自身.错误 is not None

    def 缺文件可装(自身)->bool:
        '包文件不在，但目录给出了安装目标'
        return 自身.可得性=='missing' and 自身.安装目标 is not None

    def 元信息错误(自身)->str|None:
        '包元信息读取失败的那句诊断。没有就返回 None'
        return None if 自身.元 is None else 自身.元.错误

    def 图标(自身)->str|None:
        '包元信息里的图标地址'
        return None if 自身.元 is None else 自身.元.图标

    def 成引用(自身)->dict:
        '详情槽看到的一个组合包'
        引用={
            'name':自身.名称,
            'installed':自身.已装,
            'availability':自身.可得性,
            'official':自身.官方,
            'enabled':自身.启用,
            'rows':[行.成引用() for 行 in 自身.行表],
        }
        if 自身.版本 is not None:
            引用['version']=自身.版本
        return 引用

    @staticmethod
    def 排序键(包:组合包快照)->str:
        '人读短名，卡片不因启停改位置'
        名称=包.名称
        无作用域=名称[名称.find('/')+1:] if 名称.startswith('@') else 名称
        return 短名前缀.sub('',无作用域)


################################ 注册表与运行 ################################

@数据类(frozen=True)
class 注册表组:
    'Host 给出的安装源：首源、回退，以及 pnpm 自己配置的那份'
    首源:str|None
    回退:tuple
    已解析:str|None

    @classmethod
    def 从宿主(类,值:object)->注册表组|None:
        'Host 的注册表记录。缺席表示还没读到'
        if 值 is None:
            return None
        return 类(
            首源=值['registry'],
            回退=tuple(值['fallbackRegistries']),
            已解析=值.get('resolved'),
        )


@数据类(frozen=True)
class 运行记录:
    '一次 pnpm 运行：命令、目录、已收到的输出，以及结束时的退出码'
    任务标识:str
    命令行:str
    目录:str
    输出:str
    已结束:bool=False
    退出码:int|None=None

    def 槽标识(自身,序号:int)->str:
        '一个运行一块终端。运行换了标识就跟着换，渲染器按它重建'
        return '终端'+str(序号)+'#'+自身.任务标识

    def 接输出(自身,文本:str)->运行记录:
        '把新到的一段输出接在后面'
        return 换字段(自身,输出=自身.输出+文本)

    def 结束(自身,退出码:int|None)->运行记录:
        '记下这次运行结束时的退出码。没有退出码时留空'
        return 换字段(自身,已结束=True,退出码=退出码)

    def 终端份额(自身,标签文:dict)->dict:
        '一块运行终端交给终端块的份额'
        return {
            'command':自身.命令行,'output':自身.输出,
            'running':not 自身.已结束,'exitCode':自身.退出码,
            'maxLines':12,'labels':标签文,'class':'terminal',
        }


@数据类(frozen=True)
class 安装失败:
    '一次安装失败：给人看的原因、拒绝码、不兼容点名与失败位置'
    原因:str=''
    码:str|None=None
    不兼容:tuple=()
    种类:str|None=None
    失败点:str|None=None
    待允许构建:tuple=()
    不确定:str|None=None

    @classmethod
    def 从变更结果(类,结果:dict)->安装失败:
        'Host 的失败应答收成失败事实。缺席的栏保持没有'
        错误=结果.get('error')
        包结果=结果.get('packageResult')
        return 类(
            原因='' if 错误 is None else 错误.get('diagnostic') or '',
            码=None if 错误 is None else 错误.get('code'),
            不兼容=() if 错误 is None or 错误.get('incompatible') is None else tuple(错误['incompatible']),
            种类=None if 包结果 is None else 包结果.get('kind'),
            失败点=结果.get('failedAt'),
            待允许构建=() if 结果.get('pendingBuilds') is None else tuple(结果['pendingBuilds']),
        )


@数据类(frozen=True)
class 注册表尝试:
    '一次安装问过的注册表，按先后，以及它最多会问几个'
    注册表列:tuple=()
    总数:int=0

    def 追加(自身,注册表:object,总数:int)->注册表尝试:
        '再问一个注册表，并记下这次安装最多会问几个'
        return 注册表尝试(注册表列=自身.注册表列+(注册表,),总数=总数)

    def 至少两个(自身)->bool:
        '问过不止一个源'
        return len(自身.注册表列)>1


@数据类(frozen=True)
class 检查问题:
    'Host 拒绝一次规格检查时说的：问题种类、它看到的理由与问过的源'
    种类:str
    理由:str
    问过注册表:tuple=()

    @classmethod
    def 从宿主(类,值:dict)->检查问题:
        'Host 的拒绝检查记录'
        return 类(
            种类=值['problem'],
            理由=值['reason'],
            问过注册表=() if 值.get('registries') is None else tuple(值['registries']),
        )

    def 句(自身,已解析:object)->str:
        '检查拒绝时字段下的一句'
        if 自身.种类=='network' and len(自身.问过注册表)>1:
            名单=注册表工具.展示名单(自身.问过注册表,已解析)
            return f"所有安装源都无法连接（已尝试：{名单}），请检查网络或代理设置，或更换安装源"
        对照={
            'already-installed':'该插件已安装。如需升级，请卸载后重新安装',
            'shipped':'该插件随 DSH 提供，升级 DSH 即可获得新版本',
            'not-found':'未找到相关插件',
            'not-a-package':'该路径不存在或不是有效的插件包',
            'network':'无法连接插件源，请检查网络后重试',
        }
        if 自身.种类=='invalid-spec':
            return f'无法识别这个包名或地址：{自身.理由}'
        if 自身.种类=='not-a-bundle':
            return f'这个包没有声明组合包，无法作为插件安装：{自身.理由}'
        if 自身.种类=='unknown':
            return f'无法获取插件信息：{自身.理由}'
        if 自身.种类 not in 对照:
            raise KeyError(自身.种类)
        return 对照[自身.种类]


@数据类(frozen=True)
class 已确认版本:
    '别处确认过的插件名与版本，安装对话框据此省掉规格表'
    标题:str
    版本:str


@数据类(frozen=True)
class 安装主体:
    'Host 检查过、准备安装的那个包。缺席的栏与线协议的省略一致'
    种类:str
    名称:str|None
    版本:str|None
    规格:str
    注册表:str|None
    说明:str|None=None
    主机:str|None=None
    是组合包:bool|None=None
    选择启用:bool|None=None
    存精确版本:bool=False

    @classmethod
    def 从检查(类,规格:str,检查:dict)->安装主体:
        'Host 接受的检查结果收成主体'
        return 类(
            种类=检查['kind'],
            名称=检查.get('name'),
            版本=检查.get('version'),
            规格=规格,
            注册表=检查['registry'],
            说明=检查.get('description'),
            主机=检查.get('host'),
            是组合包=检查.get('bundle'),
        )

    @classmethod
    def 从目录(类,包:组合包快照,目标:安装目标,注册表:object,启用:bool)->安装主体:
        '用目录里的精确目标拼出主体。link 来源是本地目录，不存精确版本'
        本地=目标.规格.startswith('link:')
        主体=类(
            种类='path' if 本地 else 'registry',
            名称=包.名称,
            版本=目标.版本,
            规格=目标.规格,
            注册表=注册表,
            是组合包=True,
            选择启用=启用,
            存精确版本=not 本地,
        )
        return 主体

    def 带选择(自身)->bool:
        '这一份主体来自别处确认过的条目，装完要启用'
        return 自身.选择启用 is not None

    def 换注册表(自身,注册表:object)->安装主体:
        '换成这次实际先问的源'
        return 换字段(自身,注册表=注册表)

    def 说明文(自身)->str|None:
        '主体没有说明时按种类给一句'
        if 自身.说明 is not None:
            return 自身.说明
        return {'path':'本地目录','git':'Git 仓库','tarball':'压缩包'}.get(自身.种类)

    def 成选项(自身,请求标识:str,已允许构建:object=None)->dict:
        '交给 Host 安装的选项'
        选项={'enabled':自身.选择启用 is True,'requestId':请求标识,'registry':自身.注册表}
        if 自身.存精确版本 is True:
            选项['saveExact']=True
        if 已允许构建 is not None:
            选项['approvedBuilds']=list(已允许构建)
        return 选项


@数据类(frozen=True)
class 官方注册表选择:
    '这次先问 Host 配置的源，注册表缺席表示交给 pnpm 自己的配置'
    注册表:str|None=None

    def 首问注册表(自身)->str|None:
        '交给 Host 的首问源。缺席就是 pnpm 自己配置的那份'
        return 自身.注册表

    def 键(自身,已解析:object)->str:
        '比较用的注册表键'
        return 注册表工具.键(自身.注册表,已解析)


@数据类(frozen=True)
class 自填注册表选择:
    '这次先问人自己填的地址'
    网址:str

    def 首问注册表(自身)->str:
        '交给 Host 的首问源'
        return 自身.网址

    def 键(自身,已解析:object)->str:
        '比较用的注册表键'
        return 注册表工具.键(自身.网址,已解析)


注册表选择=官方注册表选择|自填注册表选择
官方选择=官方注册表选择()


@数据类
class 注册表读取:
    '一次向 Host 要安装源的读取，用来认出晚到的应答还属不属于当前对话框'
    选择:注册表选择|None=None


################################ 安装请求 ################################
#请求与取消按对象同一性认领晚到的应答，所以不取值相等

@数据类(eq=False)
class 取消请求:
    '一次取消的进度。等待开始表示 Host 还没确认这次安装请求'
    等待开始:bool=False


@数据类(eq=False)
class 安装请求:
    '一次安装请求的进度。应答丢失后靠它认领补问回来的结果'
    请求标识:str
    已确认:bool=False
    应答丢失:bool=False
    恢复中:bool=False
    取消:取消请求|None=None


@数据类(frozen=True)
class 动作主体:
    '一次启停或卸载在忙碌表里的名分，失败提示按它分动作'
    包名:str|None
    动作:str


################################ 安装源工具 ################################

class 注册表工具:
    '安装源的比较键、对话框列出的候选，与显示名单'

    @staticmethod
    def 键(注册表:object,已解析:object)->str:
        '比较用的注册表键。pnpm 自有配置代表它所命名的地址'
        网址=已解析 if 注册表 is None else 注册表
        if 网址 is None:
            return ''
        try:
            return 规范化注册表(网址)
        except Exception:
            return 网址

    @staticmethod
    def 提供(注册表组:注册表组|None)->tuple:
        '对话框列出的源：Host 的第一源、回退，以及 pnpm 自有，各一次'
        列=[]
        if 注册表组 is not None:
            列.append(注册表组.首源)
            列.extend(注册表组.回退)
        列.append(None)
        已解析=None if 注册表组 is None else 注册表组.已解析
        提供=[]
        键列=[]
        for 注册表 in 列:
            键=注册表工具.键(注册表,已解析)
            if 键 in 键列:
                continue
            提供.append(官方注册表选择(注册表=注册表))
            键列.append(键)
        return tuple(提供)

    @staticmethod
    def 展示名单(注册表列:tuple,已解析:object)->str:
        '按中文名单分隔符拼注册表名'
        return '、'.join(注册表展示.从(项,已解析).名称 for 项 in 注册表列)

    @staticmethod
    def 是镜像(选择:注册表选择,已解析:object)->bool:
        '这份选择是否就是 PyPI 镜像'
        return 选择.键(已解析)==PyPI镜像索引


################################ 安装状态 ################################

@数据类
class 安装状态:
    '安装对话框的一份状态。宿主应答原样保存在对象字段里'
    打开:bool=False
    规格:str=''
    注册表组:注册表组|None=None
    注册表:注册表选择|None=None
    注册表展开:bool=False
    注册表错误:bool=False
    尝试:注册表尝试|None=None
    阶段:str='idle'
    输入错误:检查问题|None=None
    主体:安装主体|None=None
    运行表:tuple=()
    详情展开:bool=False
    已安装:str|None=None
    已安装版本:str|None=None
    需重启:bool=False
    失败:安装失败|None=None
    已允许构建:tuple=()
    启用中:bool=False
    请求标识:str|None=None
    已确认:已确认版本|None=None
    镜像恢复:bool=False
    重启原因:str|None=None

    @classmethod
    def 新空闲(类)->安装状态:
        '一份不与模板共享运行记录的空闲安装'
        return 类(注册表=官方选择)

    def 是否待决(自身)->bool:
        '安装是否仍由 Host 拥有'
        return 自身.阶段 in ('starting','running','cancelling','applying','unconfirmed')

    def 清结果(自身,阶段:str,主体:安装主体|None):
        '丢掉上一轮的检查与运行结果，换成这一轮的阶段与主体'
        自身.阶段=阶段
        自身.输入错误=None
        自身.主体=主体
        自身.运行表=()
        自身.尝试=None
        自身.详情展开=False
        自身.注册表展开=False
        自身.已安装=None
        自身.已安装版本=None
        自身.需重启=False
        自身.失败=None
        自身.已允许构建=()

    def 回规格(自身)->安装状态:
        '回到规格输入。规格与注册表留下，运行结果丢掉'
        下一=安装状态(打开=自身.打开,规格=自身.规格,注册表组=自身.注册表组,注册表=自身.注册表)
        if 自身.主体 is not None and 自身.主体.带选择():
            下一.主体=自身.主体
        下一.镜像恢复=自身.镜像恢复
        下一.已确认=自身.已确认
        return 下一

    def 记退出码(自身,退出码:int|None):
        '仍开放的运行记上退出码'
        自身.运行表=tuple(运行 if 运行.已结束 else 运行.结束(退出码) for 运行 in 自身.运行表)

    def 已问镜像(自身)->bool:
        '当前选择是否已经先问 npmmirror'
        if 自身.注册表 is None:
            return False
        return 注册表工具.是镜像(自身.注册表,None if 自身.注册表组 is None else 自身.注册表组.已解析)

    def 镜像恢复注册表(自身)->官方注册表选择|None:
        '确认过的 GitHub 连接失败后，给出已配置的大陆镜像。没有这项恢复时没有'
        if 自身.已确认 is not None or 自身.阶段!='failed':
            return None
        失败=自身.失败
        if 失败 is None or 失败.失败点!='spec-host' or 失败.种类 not in ('network','timeout'):
            return None
        主机=None if 自身.主体 is None else 自身.主体.主机
        if not isinstance(主机,str):
            return None
        主机=主机.lower().split(':')[0]
        if 主机!='github.com' and not 主机.endswith('.github.com'):
            return None
        已解析=None if 自身.注册表组 is None else 自身.注册表组.已解析
        for 选择 in 注册表工具.提供(自身.注册表组):
            if 选择.键(已解析)==npmmirror注册表:
                return 选择
        return None


################################ 装载快照 ################################

@数据类
class 装载快照:
    '插件装载控制的一次完整状态'
    状态:str='idle'
    刷新状态:str='idle'
    包表:tuple=()
    忙碌表:tuple=()
    提示:object=None
    安装:安装状态=None
    高亮:str|None=None

    def 有包(自身,包名:str)->组合包快照|None:
        '按包名取快照里的组合包'
        for 包 in 自身.包表:
            if 包.名称==包名:
                return 包
        return None

    def 忙(自身,包名:str)->bool:
        '这个包正在写'
        return 包名 in 自身.忙碌表

    def 行忙(自身,入口标识:str)->bool:
        '这一行正在写'
        return 装载快照.行键(入口标识) in 自身.忙碌表

    def 加忙(自身,忙碌键:str):
        '记上这个忙碌键'
        自身.忙碌表=自身.忙碌表+(忙碌键,)

    def 去忙(自身,忙碌键:str):
        '放掉这个忙碌键'
        自身.忙碌表=tuple(项 for 项 in 自身.忙碌表 if 项!=忙碌键)

    def 清高亮(自身):
        '丢掉列表高亮'
        自身.高亮=None

    @staticmethod
    def 行键(入口标识:str)->str:
        '忙碌表里一行占用的键'
        return 'row:'+入口标识


################################ 提示 ################################

@数据类(frozen=True)
class 重启用提示:
    '更改要等下次启动才生效'
    序号:int
    包名:str|None=None
    原因:str|None=None

    def 说明(自身)->str:
        '重启提示带上原因。Host 没给原因时仍要求重启'
        return 重启说明.句('restartNotice',自身.原因)


@数据类(frozen=True)
class 覆盖提示:
    '包已保存，但被更高优先级的配置覆盖'
    包名:str
    序号:int

    def 说明(自身)->str:
        '一句说明它当前没生效'
        return f'{自身.包名} 已保存，但被更高优先级的配置覆盖，当前未生效'


@数据类(frozen=True)
class 取消提示:
    '人取消了这次安装'
    序号:int

    def 说明(自身)->str:
        '一句说明插件未启用'
        return '已取消安装，插件未启用，下载的文件可能保留'


@数据类(frozen=True)
class 刷新失败提示:
    '刷新没能读到全部插件'
    序号:int

    def 说明(自身)->str:
        '一句重试提示'
        return '刷新失败，请重试'


@数据类(frozen=True)
class 安装结果提示:
    '对话框已藏起时，安装结果改用提示说出'
    结果:str
    序号:int

    def 说明(自身)->str:
        '按安装结局说一句'
        对照={
            'done':'插件安装已完成，可查看安装结果。',
            'failed':'插件安装失败，可查看安装详情。',
            'unconfirmed':'安装状态暂未确认，请查看安装任务了解详情。',
            'applying':'安装已进入收尾阶段，无法取消，可查看安装进度。',
            'unknown':'未能获取安装结果，请检查插件列表。',
        }
        if 自身.结果 not in 对照:
            raise KeyError(自身.结果)
        return 对照[自身.结果]


@数据类(frozen=True)
class 动作失败提示:
    '一次启用、停用或卸载的失败'
    动作:str
    原因:str
    序号:int
    码:str|None=None
    不兼容:tuple=()
    包名:str|None=None

    @classmethod
    def 从错误(类,错误:object,包名:str|None,动作:str,序号:int)->动作失败提示:
        '抛出的失败收成提示。拒绝保留码，其余保留原文'
        if isinstance(错误,远程应答错误):
            return 类(动作=动作,原因=错误.原因,序号=序号,码=错误.码,
                不兼容=() if 错误.不兼容 is None else tuple(错误.不兼容),包名=包名)
        return 类(动作=动作,原因=str(错误),序号=序号,包名=包名)

    def 说明(自身)->str:
        '按动作给一句失败说明。Host 的拒码说明优先于原文'
        if 自身.码 is not None:
            原因=管理错误(码=自身.码,诊断=自身.原因,不兼容=自身.不兼容).说明()
        else:
            原因=自身.原因
        if 原因=='':
            原因='Host 报告了一个错误'
        前缀={
            'enable':'启用失败：',
            'disable':'停用失败：',
            'uninstall':'卸载失败：',
            'rowEnable':'组件启用失败：',
            'rowDisable':'组件停用失败：',
        }
        if 自身.动作 not in 前缀:
            raise KeyError(自身.动作)
        return 前缀[自身.动作]+str(原因)


################################ 服务应答 ################################

class 服务结果工具:
    '把本树服务的返回收成界面沿用的 ok 信封'

    @staticmethod
    def 收取(调用:可调用)->dict:
        '调用本树服务，返回值或异常都收成 ok 信封'
        try:
            值=调用()
        except Exception as 错误:
            if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
                return {'ok':False,'error':{'code':错误.code,'message':错误.message}}
            return {'ok':False,'error':{'message':str(错误)}}
        return {'ok':True,'value':值}
