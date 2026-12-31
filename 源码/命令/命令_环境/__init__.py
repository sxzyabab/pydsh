'外壳环境注册表。每次工具执行前注入受信任的 DSH_* 快照，贡献方不能占用家目录、外壳标记和会话身份'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy import re
lazy from operator import attrgetter as 取属性,itemgetter as 获取项
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from ...工具.主目录路径 import 主目录路径工具,主目录环境键
lazy from ..命令 import 托管环境前缀
lazy from .异常 import 命令解释器环境错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

__all__=(
    '命令_环境插件','命令环境配置',
    '主目录环境键','命令解释器键','会话ID键','会话记录路径键','保留环境键',
    '命令解释器环境注册表',
)


class 命令环境配置(BaseModel):
    '外壳环境注册表的配置。只决定家目录，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    家目录:str|None=Field(None,alias='dshHome',description='Harness 用户数据根，省略时按 PYDSH_HOME 与 ~/.pydsh 解析')


命令解释器键=托管环境前缀+'SHELL'
会话ID键=托管环境前缀+'SESSION_ID'
会话记录路径键=托管环境前缀+'SESSION_JSONL'
保留环境键=set((主目录环境键,命令解释器键,会话ID键))
环境键后缀模式=re.compile(r'^[A-Z][A-Z0-9_]*\Z',re.ASCII)

class 环境登记工具:
    '登记或收集不合法时抛本包异常'

    @staticmethod
    def 拒绝环境登记(说明:str):
        '登记或收集不合法时抛本包异常'
        raise 命令解释器环境错误(说明)

@数据类(frozen=True)
class 环境贡献:
    '一份 DSH_* 贡献：名字、变量声明表与按次解析器。变量声明本身是线协议描述'
    名字:str
    变量表:dict
    解析:可调用


class 命令解释器环境注册表(服务):
    '插件登记额外的 DSH_*。家目录和 shell 标记归注册表'
    依赖=[]
    Config=命令环境配置

    def __init__(自身,上下文:上下文,配置值:命令环境配置):
        '安装 shellEnv，并解析家目录'
        super().__init__(上下文,'shellEnv')
        自身.贡献方表={}
        自身.键拥有者={}
        自身.家目录=主目录路径工具.解析主目录(配置值.家目录)

    def 登记(自身,名字:str,变量表:dict,解析:可调用)->object:
        '名字和键都要唯一。随当前纤程拆除'
        def 挂上贡献方()->可调用:
            #名字必须非空，且不能与已登记的贡献方重名
            if not isinstance(名字,str) or len(名字.strip())==0:
                环境登记工具.拒绝环境登记('命令环境：贡献方名称不能为空')
            if 名字 in 自身.贡献方表:
                环境登记工具.拒绝环境登记(f'命令环境：贡献方 "{名字}" 已经登记')
            #键须带托管前缀且后缀合法，不能占用保留键或别人的键
            键项列表=list(变量表.items())
            for 环境键,变量声明 in 键项列表:
                后缀=环境键[len(托管环境前缀):] if isinstance(环境键,str) and 环境键.startswith(托管环境前缀) else None
                if 后缀 is None or 环境键后缀模式.fullmatch(后缀) is None:
                    环境登记工具.拒绝环境登记(f'命令环境：贡献方 "{名字}" 声明了非法键 "{环境键}"')
                if 环境键 in 保留环境键:
                    环境登记工具.拒绝环境登记(f'命令环境：贡献方 "{名字}" 不能占用保留键 "{环境键}"')
                描述=变量声明['description'] if 'description' in 变量声明 else None
                if not isinstance(描述,str) or len(描述.strip())==0:
                    环境登记工具.拒绝环境登记(f'命令环境：贡献方 "{名字}" 必须说明 "{环境键}"')
                if 环境键 in 自身.键拥有者:
                    环境登记工具.拒绝环境登记(f'命令环境：键 "{环境键}" 已由 "{自身.键拥有者[环境键]}" 占用，"{名字}" 不能再占用')
            #写入贡献方表和键拥有者，拆除函数负责摘掉
            自身.贡献方表[名字]=环境贡献(名字,变量表,解析)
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
        for 贡献方 in sorted(自身.贡献方表.values(),key=取属性('名字')):
            名字=贡献方.名字
            解析结果=贡献方.解析(执行)
            if 解析结果 is None:
                解析结果={}
            变量表=贡献方.变量表
            for 环境键,环境值 in 解析结果.items():
                if 环境键 not in 变量表:
                    环境登记工具.拒绝环境登记(f'命令环境：贡献方 "{名字}" 返回了未声明的键 "{环境键}"')
                if not isinstance(环境值,str):
                    环境登记工具.拒绝环境登记(f'命令环境：贡献方 "{名字}" 给 "{环境键}" 的值不是字符串')
                环境值表[环境键]=环境值
        #键名排序，让同一次快照顺序稳定
        return dict(sorted(环境值表.items(),key=获取项(0)))

    def 列出贡献键(自身)->list:
        '只列出插件贡献的键，不含注册表自带的内置变量'
        贡献键=[]
        for 贡献方 in 自身.贡献方表.values():
            for 环境键,变量声明 in 贡献方.变量表.items():
                贡献键.append({
                    'contributor':贡献方.名字,
                    'description':变量声明['description'],
                    'key':环境键,
                })
        贡献键.sort(key=获取项('key'))
        return 贡献键

class 命令_环境插件:
    '装上注册表，并贡献当前会话的 JSONL 路径'
    依赖=[]
    可选依赖=['sessionPersistence']#没有持久化后端时这一项贡献空变量表
    Config=命令环境配置

    def __init__(自身,上下文:上下文,配置值:命令环境配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        注册表=命令解释器环境注册表(上下文,自身.配置值)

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

        注册表.登记(
            'session-persistence',
            {
                会话记录路径键:{
                    'description':'当前会话 JSONL 的绝对目标路径，仅当活动的持久化后端提供该路径时存在。',
                },
            },
            解析会话持久化,
        )

default=命令_环境插件
