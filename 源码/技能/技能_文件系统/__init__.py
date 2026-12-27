'本地技能根的发现和监视。发现层在 发现.py，监视层在 监视.py'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from pydantic import BaseModel,ConfigDict,Field
from . import 发现,异常,监视,提供方
from .发现 import 变更工具名
from .监视 import 默认监视稳定阈值毫秒,默认监视轮询间隔毫秒,默认监视项目上限
from .提供方 import 文件系统技能提供方
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...文件系统.文件系统 import 文件系统目标,存在观察载荷,缺失观察载荷
    from ...内核.工具 import 工具执行
    from ..技能 import 提供方控制

__all__=[#仅中文公开名；Cordis 英文槽不入表
    '默认监视稳定阈值毫秒','默认监视轮询间隔毫秒','默认监视项目上限',
    '技能_文件系统插件','技能文件系统配置',
]


class 技能文件系统配置(BaseModel):
    '本地技能提供方的部署配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方名:str=Field('filesystem',alias='providerName',min_length=1,description='登记到 skills 的提供方名')
    包含默认根:bool=Field(True,alias='includeDefaultRoots',description='是否扫描默认技能根')
    家目录:str|None=Field(None,alias='dshHome',description='Harness 用户数据根')
    智能体家目录:str|None=Field(None,alias='agentsHome',description='智能体配置根，覆盖环境变量')
    自定义技能目录:tuple[str,...]=Field((),alias='customSkillDirs',description='额外扫描的技能目录')
    监视:bool=Field(True,alias='watch',description='是否监视技能根变化')
    监视用轮询:bool=Field(False,alias='watchUsePolling',description='是否用轮询代替原生事件')
    监视稳定毫秒:int=Field(默认监视稳定阈值毫秒,alias='watchStabilityThresholdMs',ge=0,description='文件变化后多久算稳定')
    监视轮询毫秒:int=Field(默认监视轮询间隔毫秒,alias='watchPollIntervalMs',gt=0,description='轮询监视的间隔')
    监视项目上限:int=Field(默认监视项目上限,alias='watchMaxProjects',ge=1,description='同时监视几个项目')
    跟随符号链接:bool=Field(True,alias='watchFollowSymlinks',description='监视是否跟随符号链接')
    捆绑技能目录:str|None=Field(None,alias='bundledSkillDir',description='随包技能目录')

class 技能_文件系统插件:
    '在 ctx.skills 上注册本地文件系统技能提供方'
    依赖=['skills']
    可选依赖=['fs']#有文件系统服务就走它，没有就走宿主直读
    Config=技能文件系统配置

    def __init__(自身,上下文:上下文,配置值:技能文件系统配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记提供方，并把监视拆除接到副作用'
        上下文=自身.上下文
        配置值=自身.配置值
        技能提供方=None#拆除回调要拿到同一次构造出来的实例
        def 构造(控制:提供方控制)->文件系统技能提供方:
            '构造提供方并交给注册表'
            nonlocal 技能提供方
            技能提供方=文件系统技能提供方(上下文,控制,配置值)
            return 技能提供方
        上下文.skills.登记提供方(构造)
        def 监视副作用()->可调用:
            '把监视器拆除接到纤程'
            def 拆除监视():
                '关闭全部监视器'
                技能提供方.拆除()
            return 拆除监视
        上下文.副作用(监视副作用,'skill-filesystem watcher')
        def 收到观察(目标:文件系统目标,_观察:存在观察载荷|缺失观察载荷|None=None,行动者:工具执行|None=None,*剩余:object):
            '只认 edit/write。目标是跨包 dict'
            if 变更工具名(行动者) is None:
                return
            技能提供方.观察宿主变更(目标.展示路径)
        上下文.监听('fs/observed',收到观察)

default=技能_文件系统插件
