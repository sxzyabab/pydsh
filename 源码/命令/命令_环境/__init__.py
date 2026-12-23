'外壳环境注册表。每次工具执行前注入受信任的 DSH_* 快照，贡献方不能占用家目录、外壳标记和会话身份'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
import re
from operator import itemgetter as 获取项
from ...依赖.cordis import 服务
from ...依赖.schemastery import 字符串字段
from ...工具.主目录路径 import 解析主目录,主目录环境键
from ..命令 import 托管环境前缀
from .异常 import 命令解释器环境错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

__all__=(
    '命令_环境插件',
    '主目录环境键','命令解释器键','会话ID键','会话记录路径键','保留环境键',
    '命令解释器环境注册表',
)

配置={
    'dshHome':字符串字段(),
}
命令解释器键=托管环境前缀+'SHELL'
会话ID键=托管环境前缀+'SESSION_ID'
会话记录路径键=托管环境前缀+'SESSION_JSONL'
保留环境键=set((主目录环境键,命令解释器键,会话ID键))
环境键后缀模式=re.compile(r'^[A-Z][A-Z0-9_]*\Z',re.ASCII)

def 拒绝环境登记(说明:str):
    '登记或收集不合法时抛本包异常'
    raise 命令解释器环境错误(说明)

class 命令解释器环境注册表(服务):
    '插件登记额外的 DSH_*。家目录和 shell 标记归注册表'
    依赖=[]
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '安装 shellEnv，并解析家目录'
        super().__init__(上下文,'shellEnv')
        if 配置值 is None:
            配置值={}
        自身.贡献方表={}
        自身.键拥有者={}
        自身.家目录=解析主目录(配置值['dshHome'] if 'dshHome' in 配置值 else None)

    def 登记(自身,贡献方:dict)->object:
        '名字和键都要唯一。随当前纤程拆除'
        def 挂上贡献方()->可调用:
            #名字必须非空，且不能与已登记的贡献方重名
            名字=贡献方['name']
            if not isinstance(名字,str) or len(名字.strip())==0:
                拒绝环境登记('命令环境：贡献方名称不能为空')
            if 名字 in 自身.贡献方表:
                拒绝环境登记(f'命令环境：贡献方 "{名字}" 已经登记')
            #键须带托管前缀且后缀合法，不能占用保留键或别人的键
            变量表=贡献方['variables'] if 'variables' in 贡献方 else None
            if 变量表 is None:
                变量表={}
            键项列表=list(变量表.items())
            for 环境键,变量声明 in 键项列表:
                后缀=环境键[len(托管环境前缀):] if isinstance(环境键,str) and 环境键.startswith(托管环境前缀) else None
                if 后缀 is None or 环境键后缀模式.fullmatch(后缀) is None:
                    拒绝环境登记(f'命令环境：贡献方 "{名字}" 声明了非法键 "{环境键}"')
                if 环境键 in 保留环境键:
                    拒绝环境登记(f'命令环境：贡献方 "{名字}" 不能占用保留键 "{环境键}"')
                描述=变量声明['description'] if 'description' in 变量声明 else None
                if not isinstance(描述,str) or len(描述.strip())==0:
                    拒绝环境登记(f'命令环境：贡献方 "{名字}" 必须说明 "{环境键}"')
                if 环境键 in 自身.键拥有者:
                    拒绝环境登记(f'命令环境：键 "{环境键}" 已由 "{自身.键拥有者[环境键]}" 占用，"{名字}" 不能再占用')
            #写入贡献方表和键拥有者，拆除函数负责摘掉
            自身.贡献方表[名字]=贡献方
            for 环境键,_变量声明 in 键项列表:
                自身.键拥有者[环境键]=名字

            def 摘掉贡献方():
                自身.贡献方表.pop(名字,None)
                for 环境键,_变量声明 in 键项列表:
                    自身.键拥有者.pop(环境键,None)

            return 摘掉贡献方

        return 自身.ctx.副作用(挂上贡献方,'shellEnv.register()')

    def 收集(自身,执行:工具执行)->dict:
        '为一次工具执行拼快照。解析器只能返回自己声明过的字符串'
        #先放入家目录和外壳标记，有智能体时再写会话身份
        环境值表={
            主目录环境键:自身.家目录,
            命令解释器键:'1',
        }
        智能体=执行.智能体
        if 智能体 is not None:
            环境值表[会话ID键]=智能体.session.header['id']
        #按贡献方名字顺序并入解析结果
        for 贡献方 in sorted(自身.贡献方表.values(),key=获取项('name')):
            名字=贡献方['name']
            解析结果=贡献方['resolve'](执行)
            if 解析结果 is None:
                解析结果={}
            变量表=贡献方['variables']
            for 环境键,环境值 in 解析结果.items():
                if 环境键 not in 变量表:
                    拒绝环境登记(f'命令环境：贡献方 "{名字}" 返回了未声明的键 "{环境键}"')
                if not isinstance(环境值,str):
                    拒绝环境登记(f'命令环境：贡献方 "{名字}" 给 "{环境键}" 的值不是字符串')
                环境值表[环境键]=环境值
        #键名排序，让同一次快照顺序稳定
        return dict(sorted(环境值表.items(),key=获取项(0)))

    def 列出贡献键(自身)->list:
        '只列出插件贡献的键，不含注册表自带的内置变量'
        贡献键=[]
        for 贡献方 in 自身.贡献方表.values():
            名字=贡献方['name']
            if 'variables' not in 贡献方:
                continue
            for 环境键,变量声明 in 贡献方['variables'].items():
                贡献键.append({
                    'contributor':名字,
                    'description':变量声明['description'],
                    'key':环境键,
                })
        贡献键.sort(key=获取项('key'))
        return 贡献键

class 命令_环境插件:
    '装上注册表，并贡献当前会话的 JSONL 路径'
    依赖=[]
    可选依赖=['sessionPersistence']#没有持久化后端时这一项贡献空变量表
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        注册表=命令解释器环境注册表(上下文,配置值)

        def 解析会话持久化(执行:工具执行)->dict:
            智能体=执行.智能体
            if 智能体 is None:
                return {}
            持久化=上下文.获取服务('sessionPersistence',False)
            if 持久化 is None:
                return {}
            位置=持久化.定位(智能体.session.header)
            #只有 jsonl 后端带可注入的文件路径
            if 位置['kind']=='jsonl':
                return {会话记录路径键:位置['path']}
            return {}

        注册表.登记({
            'name':'session-persistence',
            'variables':{
                会话记录路径键:{
                    'description':'当前会话 JSONL 的绝对目标路径，仅当活动的持久化后端提供该路径时存在。',
                },
            },
            'resolve':解析会话持久化,
        })

default=命令_环境插件
