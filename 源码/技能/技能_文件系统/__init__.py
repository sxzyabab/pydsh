'''本地技能根的发现与监视。

本包只做一件事：把本机的标准根交给注册表，并在磁盘变化时让目录作废。
技能文件怎么读、目录怎么布局，都在 技能/技能 里，本包不重复。
'''
from __future__ import annotations
lazy import os
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.主目录路径 import 主目录路径工具
lazy from ..技能 import 技能根,标准根,技能来源,来源自定义,自定义排名
lazy from . import 异常,监视
lazy from .异常 import 技能文件系统错误
lazy from .监视 import 默认监视稳定阈值毫秒,默认监视轮询间隔毫秒,默认监视项目上限
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...文件系统.文件系统 import 文件系统目标,存在观察载荷,缺失观察载荷
    from ...内核.工具 import 工具执行

__all__=[#仅中文公开名；Cordis 英文槽不入表
    '默认监视稳定阈值毫秒','默认监视轮询间隔毫秒','默认监视项目上限',
    '技能_文件系统插件','技能文件系统配置','技能文件系统错误',
]

随包目录环境键='DSH_BUNDLED_SKILL_DIR'
#只有这两个工具写出来的路径会同步作废目录；其它工具不碰技能文件
变更工具名集=frozenset(('edit','write'))


class 技能文件系统配置(BaseModel):
    '本地技能提供方的部署配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方名:str=Field('filesystem',alias='providerName',min_length=1,description='登记到 skills 的来源名')
    包含默认根:bool=Field(True,alias='includeDefaultRoots',description='是否扫描默认技能根')
    家目录:str|None=Field(None,alias='dshHome',description='Harness 用户数据根')
    智能体家目录:str|None=Field(None,alias='agentsHome',description='智能体配置根，覆盖环境变量')
    自定义技能目录:tuple[str,...]=Field((),alias='customSkillDirs',description='额外扫描的技能目录')
    监视:bool=Field(True,alias='watch',description='是否监视技能根变化')
    监视用轮询:bool=Field(False,alias='watchUsePolling',description='是否用轮询代替原生事件')
    监视稳定毫秒:int=Field(默认监视稳定阈值毫秒,alias='watchStabilityThresholdMs',ge=0,description='文件变化后多久算稳定')
    监视轮询毫秒:int=Field(默认监视轮询间隔毫秒,alias='watchPollIntervalMs',gt=0,description='轮询监视的间隔')
    监视项目上限:int=Field(默认监视项目上限,alias='watchMaxProjects',ge=1,description='同时监视几个项目')
    捆绑技能目录:str|None=Field(None,alias='bundledSkillDir',description='随包技能目录')

    def 解析主目录(自身)->str:
        '显式配置优先，其次 PYDSH_HOME，最后 ~/.pydsh；不存在时创建'
        return 主目录路径工具.解析主目录(自身.家目录)

    def 解析智能体家目录(自身)->str:
        '显式配置优先，其次 DSH_AGENTS_HOME，最后 ~/.agents。与主目录互不覆盖'
        return 主目录路径工具.解析智能体配置目录(自身.智能体家目录)

    def 解析捆绑技能目录(自身)->str|None:
        '显式配置优先。关掉默认根时不读环境变量，免得隔离提供方看见别人的根'
        if 自身.捆绑技能目录 is not None:
            return os.path.abspath(自身.捆绑技能目录)
        if not 自身.包含默认根:
            return None
        来自环境=os.environ.get(随包目录环境键)
        #空串与未设置等价，否则 abspath('') 会把进程当前目录当成随包技能根
        if 来自环境 is None or not 来自环境.strip():
            return None
        return os.path.abspath(来自环境)

    def 监视参数(自身)->监视.监视配置:
        '把本配置的四个监视字段收成监视器要的那一份，字段只在这里定义一次'
        return 监视.监视配置(
            用轮询=自身.监视用轮询,
            稳定毫秒=自身.监视稳定毫秒,
            轮询毫秒=自身.监视轮询毫秒,
            项目上限=自身.监视项目上限,
        )


class 文件系统技能来源(技能来源):
    '''本机标准根上的技能，同时拥有监视器：磁盘一变就让注册表作废。

    扫描前把根表交给监视器这件事，用父类的 扫描前 回调完成。
    '''
    def __init__(自身,配置值:技能文件系统配置,使失效,记警告):
        '按配置算好固定部分，监视器的失效回调来自这次注册'
        for 目录 in 配置值.自定义技能目录:
            if not 目录.strip():
                raise 技能文件系统错误(
                    '技能文件系统来源：自定义技能目录不能是空串，空串会被当成进程当前目录扫描')
        自身.配置值=配置值
        自身.主目录=配置值.解析主目录()#解析会建目录，算一次就够，不必每次扫描重算
        自身.智能体家目录=配置值.解析智能体家目录()
        自身.捆绑技能目录=配置值.解析捆绑技能目录()
        自身.监视=监视.技能根监视(
            使失效=使失效,记警告=记警告,配置=配置值.监视参数(),
        )
        自身.已拆除=False
        super().__init__(根列表=自身.根表,提供方名=配置值.提供方名,扫描前=自身._盯住)

    def 根表(自身,工作目录:str|None)->list:
        '本查找要扫的根，按排名从高到低'
        if not 自身.配置值.包含默认根:
            return [技能根(路径=os.path.abspath(路径),来源=来源自定义,排名=自定义排名) for 路径 in 自身.配置值.自定义技能目录]
        return 标准根(
            工作目录=工作目录,
            主目录=自身.主目录,
            智能体家目录=自身.智能体家目录,
            自定义目录=自身.配置值.自定义技能目录,
            随包目录=自身.捆绑技能目录,
        )

    def 观察宿主变更(自身,路径:str):
        '第一方文件系统变更后同步作废目录'
        自身.监视.观察宿主变更(路径)

    def 拆除(自身):
        '关闭监视器；重复调用是空操作'
        if 自身.已拆除:
            return
        自身.已拆除=True
        自身.监视.拆除()

    def _盯住(自身,根表:list):
        '扫描前把当前根表交给监视器，让它盯对地方'
        if not 自身.已拆除 and 自身.配置值.监视:
            自身.监视.观察根(根表)


class 技能_文件系统插件:
    '在 skills 上注册本地文件系统技能来源'
    依赖=['skills']
    可选依赖=['fs']#fs/observed 只在有文件系统服务时才发；缺了它本包照常发现技能
    Config=技能文件系统配置

    def __init__(自身,上下文:上下文,配置值:技能文件系统配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值
        自身.来源=None#登记来源时同步构造，拆除回调与观察回调都读这一个字段

    def 初始化(自身):
        '登记来源，把监视拆除接到副作用，并订阅第一方写入观察'
        上下文=自身.上下文
        配置值=自身.配置值

        def 构造(使失效)->文件系统技能来源:
            '构造来源并交给注册表'
            自身.来源=文件系统技能来源(配置值,使失效,上下文.日志.警告)
            return 自身.来源

        上下文.skills.登记来源(构造)

        def 拆除监视():
            '关闭全部监视器'
            if 自身.来源 is not None:
                自身.来源.拆除()

        上下文.副作用(拆除监视,'技能文件系统监视')

        def 收到观察(目标:文件系统目标,_观察:存在观察载荷|缺失观察载荷|None=None,行动者:工具执行|None=None,*剩余:object):
            '只认 edit 与 write。目标是跨包对象'
            if 行动者 is None or 行动者.工具名 not in 变更工具名集:
                return
            if 自身.来源 is not None:
                自身.来源.观察宿主变更(目标.展示路径)

        上下文.监听('fs/observed',收到观察)


default=技能_文件系统插件
