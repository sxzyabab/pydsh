'把本地项目/用户技能根映射进 ctx.skills 的提供方'
from __future__ import annotations
import os
from dataclasses import replace as 替换
from typing import TYPE_CHECKING as 仅类型检查
from ..技能 import 技能提供方,技能提供方观察,目录基址
from .发现 import (
    项目dsh排名,
    项目agents排名,
    自定义排名,
    用户dsh排名,
    用户agents排名,
    捆绑技能排名,
    解析dsh家目录,
    发现根,
    解析技能文件,
    可选文件系统,
    查找项目根,
    技能根,
)
from .监视 import 技能根监视,解析监视配置
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..技能 import 技能,查找选项,提供方控制

__all__=['文件系统技能提供方']

class 文件系统技能提供方(技能提供方):
    '把本地项目/用户技能根映射进 ctx.skills 的提供方'
    def __init__(自身,上下文:上下文,控制:提供方控制,配置:dict|None=None):
        '解析配置。配置是插件配置，控制是这次注册'
        if 配置 is None:
            配置={}
        提供方名=配置['providerName'] if 'providerName' in 配置 else 'filesystem'
        super().__init__(提供方名)
        包含默认根=配置['includeDefaultRoots'] if 'includeDefaultRoots' in 配置 else True
        自身.包含默认根=包含默认根
        自身.dsh家=解析dsh家目录(配置['dshHome'] if 'dshHome' in 配置 else None)
        if 'agentsHome' in 配置:#显式配置优先于环境变量
            自身.agents家=os.path.abspath(配置['agentsHome'])
        elif 'DSH_AGENTS_HOME' in os.environ:#键在就算，空串也走绝对化
            自身.agents家=os.path.abspath(os.environ['DSH_AGENTS_HOME'])
        else:
            自身.agents家=os.path.abspath(os.path.join(os.path.expanduser('~'),'.agents'))
        自定义=配置['customSkillDirs'] if 'customSkillDirs' in 配置 else []
        自身.自定义技能目录=[os.path.abspath(自定义根) for 自定义根 in 自定义]
        自身.ctx=上下文
        自身.监视=技能根监视(上下文,控制.使失效,解析监视配置(配置))
        if 'bundledSkillDir' in 配置:
            捆绑=配置['bundledSkillDir']
        elif 包含默认根 is True and 'DSH_BUNDLED_SKILL_DIR' in os.environ:#关掉默认根时不读环境，避免隔离提供方看见别人的根
            捆绑=os.environ['DSH_BUNDLED_SKILL_DIR']
        else:
            捆绑=None
        if 捆绑 is None:
            自身.捆绑技能目录=None
        else:
            自身.捆绑技能目录=os.path.abspath(捆绑)
        自身.已拆除=False

    def 列出(自身,选项:查找选项|None)->技能提供方观察:
        '为对工作目录敏感的发现。监视器起不来就把已读到的候选标成不完整'
        工作目录=None if 选项 is None else 选项.工作目录
        根列表=自身.根列表(工作目录)
        完整=True
        try:#监视起不来也留下已经扫到的候选
            自身.监视.观察根(根列表)
        except BaseException as 错误:
            if 自身.已拆除 is True:
                raise 错误
            完整=False
        候选列表=[]
        for 扫描根 in 根列表:
            for 一份 in 发现根(扫描根,自身.ctx,自身.名):
                候选列表.append(一份)
        return 技能提供方观察(候选列表,完整)

    def 获取(自身,候选:技能,选项:查找选项|None)->技能|None:
        '从候选的文件定位器加载正文。文件没了则 None'
        定位器=候选.定位器
        解析结果=解析技能文件(定位器.路径,自身.ctx,候选.来源=='bundled')#捆绑根不走文件系统服务，直接读宿主
        if 解析结果 is None:
            return None
        return 替换(解析结果,来源=候选.来源,提供方名=自身.名,资源基址=目录基址(定位器.目录))

    def 观察宿主变更(自身,路径:str):
        '第一方文件系统变更后同步使本提供方失效'
        自身.监视.观察宿主变更(路径)

    def 拆除(自身):
        '关闭每一个宿主监视器并收容迟到的文件系统回调'
        if 自身.已拆除 is True:
            return
        自身.已拆除=True
        自身.监视.拆除()

    def 根列表(自身,工作目录:str|None)->list:
        '解析本查找的扫描根'
        根列表=[]
        if 自身.包含默认根 is True and 工作目录 is not None:
            项目根=查找项目根(os.path.abspath(工作目录),可选文件系统(自身.ctx))
            根列表.append(技能根(os.path.join(项目根,'.pydsh','skills'),'project-dsh',项目dsh排名,项目根))
            根列表.append(技能根(os.path.join(项目根,'.agents','skills'),'project-agents',项目agents排名,项目根))
        for 路径 in 自身.自定义技能目录:
            根列表.append(技能根(路径,'custom',自定义排名))
        if 自身.包含默认根 is True:
            根列表.append(技能根(os.path.join(自身.dsh家,'skills'),'user-dsh',用户dsh排名,跳过系统=True))
            根列表.append(技能根(os.path.join(自身.agents家,'skills'),'user-agents',用户agents排名))
        if 自身.捆绑技能目录 is not None:
            根列表.append(技能根(自身.捆绑技能目录,'bundled',捆绑技能排名,信任宿主=True))
        return 根列表
