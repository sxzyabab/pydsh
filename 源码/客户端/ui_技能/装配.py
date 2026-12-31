'登记 / 技能源、词表，以及按 skill 键的工具行和引用方框'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 技能错误
lazy from ...工具.工作区路径 import 工作区路径工具#技能文件地址
lazy from ..ui_基础界面组件 import 名次匹配#与命令菜单同一套排序
lazy from . import (
    技能行,
    技能引用,
)
lazy from .用户文本规则 import 技能引用规则#原文技能规则
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['技能行','技能引用','技能界面插件']

@数据类
class 目录条目:
    '一次技能目录拉取的结果。技能列表为 None 表示还在拉'
    技能列表:list|None=None

class 技能界面插件:
    '登记 / 技能源，以及技能引用方框和工具行'
    依赖=['inputTriggers','sessions','slots','sessionSkillCatalog','sidebarRight','uiConversation']#触发源、会话、槽位、技能名录、侧栏、对话

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.uiConversation.userText.register(技能引用规则)
        技能接口=上下文.sessionSkillCatalog#技能名录
        会话服务=上下文.sessions#会话
        触发服务=上下文.inputTriggers#斜杠触发服务
        拉取表={}#会话 → 目录条目
        监听表={}#会话 → 词表监听

        def 报词表(会话标识:object):
            '通知这一场的词表监听。一个监听失败不挡住其余'
            副本=list(监听表[会话标识]) if 会话标识 in 监听表 else []
            for 监听 in 副本:
                try:#一个监听失败不挡住其余
                    监听()
                except Exception as 错误:
                    上下文.日志.错误('[ui-skill] lexicon listener failed:',错误)

        def 取目录(会话标识:object)->目录条目:
            '按会话取一次技能目录。失败不留下这个键'
            已有=拉取表.get(会话标识)
            if 已有 is not None and 已有.技能列表 is not None:#已经落定
                return 已有
            条目=目录条目()
            拉取表[会话标识]=条目#先占住这个键
            try:#拉完才落定
                if 会话服务.binding(会话标识) is None:
                    raise 技能错误('skill catalog requires a retained session "'+str(会话标识)+'"')
                def 读技能(引用:object)->list:
                    '历史打开之后再列技能'
                    状态=引用.binding.session.读快照()
                    if 状态.打开状态!='open':
                        if 状态.打开错误 is not None:
                            raise 状态.打开错误
                        raise 技能错误('session "'+str(会话标识)+'" is not open')
                    结果=技能接口.列出技能({'sessionId':会话标识},None)
                    return 结果['skills']
                列表=会话服务.using(会话标识,{'source':'skillCatalog','signal':None},读技能)
                条目.技能列表=列表
                报词表(会话标识)
                return 条目
            except BaseException:#失败不得毒化这个键
                if 拉取表.get(会话标识) is 条目:
                    del 拉取表[会话标识]
                raise

        def 清目录(会话标识:object,*位置参数:object):
            '丢掉这一场的目录并通知词表'
            条目=拉取表.get(会话标识)
            if 条目 is None:
                return
            del 拉取表[会话标识]
            报词表(会话标识)

        def 清全部目录(*位置参数:object):
            '清空全部会话的目录'
            for 会话标识 in list(拉取表.keys()):
                清目录(会话标识)

        def 取候选(会话:dict,选项:dict)->list:
            '按查询过滤这一场的技能。子智能体没有用户技能目录'
            if 会话服务.subagentAddress(会话['sessionId']) is not None:
                return []
            技能列表=取目录(会话['sessionId']).技能列表
            结果=[]
            for 技能 in 名次匹配.按名排序(技能列表,选项['query']):#前缀优先
                if 技能['modelInvocable']:
                    次要=技能['description']
                else:
                    次要='仅用户'+' · '+技能['description']
                结果.append({'name':技能['name'],'description':次要})
            return 结果

        def 预取目录(会话:dict):
            '作用域诞生时预取这一场。失败留给下一次候选再取'
            if 会话服务.subagentAddress(会话['sessionId']) is not None:
                return
            try:#失败不外抛
                取目录(会话['sessionId'])
            except Exception:
                return

        def 取词表(会话:dict)->list|None:
            '已落定目录的技能名。还没落定或失败则缺席'
            条目=拉取表.get(会话['sessionId'])
            if 条目 is None or 条目.技能列表 is None:
                return None
            return [技能['name'] for 技能 in 条目.技能列表]

        def 订阅词表(会话:dict,监听:可调用)->可调用:
            '登记这一场的词表失效监听，返回退订'
            会话标识=会话['sessionId']
            集合=监听表.get(会话标识)
            if 集合 is None:
                集合=set()
                监听表[会话标识]=集合
            集合.add(监听)
            def 退订():
                '从这一场摘掉这个监听'
                集合.discard(监听)
                if len(集合)==0 and 监听表.get(会话标识) is 集合:
                    del 监听表[会话标识]
            return 退订

        def 打开引用(会话:dict,引用:dict)->bool:
            '子智能体不预览。目录已落定则立刻打开，否则拉完再打开'
            会话标识=会话['sessionId']
            if 会话服务.subagentAddress(会话标识) is not None:
                return False
            列表=会话服务.list.取快照()['byId']
            摘要=列表[会话标识] if 会话标识 in 列表 else None
            工作目录=None if 摘要 is None else 摘要.get('cwd')
            目标=引用['ref']
            def 打开目录(目录:list)->bool:
                '按 /名字 找到路径后在侧栏打开'
                路径=None
                for 技能 in 目录:
                    if '/'+技能['name']==目标:
                        路径=技能['path'] if 'path' in 技能 else None
                        break
                if 路径 is None:
                    return False
                上下文.sidebarRight.打开资源(工作区路径工具.文件地址为(会话标识,工作目录,路径))
                return True
            已有=拉取表.get(会话标识)
            if 已有 is not None and 已有.技能列表 is not None:
                return 打开目录(已有.技能列表)
            try:#还没有目录就先取
                条目=取目录(会话标识)
                打开目录(条目.技能列表)
            except Exception as 错误:
                上下文.日志.错误('[ui-skill] reference preview failed:',错误)
            return True

        def 选定(载荷:dict)->dict:
            '选定后插入字面 /名字 和尾空格'
            return {'text':'/'+载荷['candidate']['name']+' '}

        def 计算注入面(会话标识:object)->dict:
            '按这一条消息的会话准备预览'
            def 打开技能(名称:str):
                '这一场还在才打开 /名字'
                if 会话服务.scope(会话标识) is None:
                    return
                打开引用({'sessionId':会话标识},{'ref':'/'+名称})
            return {'openSkill':打开技能}

        来源={
            'trigger':'/',
            'name':'skill',
            'order':2,
            'candidates':取候选,
            'warm':预取目录,
            'lexicon':取词表,
            'subscribeLexicon':订阅词表,
            'openReference':打开引用,
            'onPick':选定,
        }

        def 登记工具行()->object:
            '等 tool.call.toolview 出现后登记 skill 行'
            return 上下文.slots.register({'name':'tool.call.toolview','key':'skill'},技能行.技能行)

        def 登记文本节点()->object:
            '等用户文本节点槽出现后登记技能引用方框'
            return 上下文.slots.register({
                'name':'conversation.user.text.node',
                'key':'skill',
                'priority':100,
                'inject':计算注入面,
            },技能引用.技能引用)

        def 挂源()->可调用:
            '把 / 技能源写入花名册'
            注销=触发服务.registerSource(来源)
            def 拆除():
                '从花名册摘掉本源并清掉全部目录'
                注销()
                清全部目录()
            return 拆除

        上下文.slots.inject('tool.call.toolview',登记工具行)
        上下文.slots.inject('conversation.user.text.node',登记文本节点)
        上下文.监听('agent-preset/selected',清目录)#预设切换丢掉这一场
        上下文.监听('connection/reset',清全部目录)#连接重置清空全部
        上下文.副作用(挂源,'ui-skill: source')#生命周期

default=技能界面插件
