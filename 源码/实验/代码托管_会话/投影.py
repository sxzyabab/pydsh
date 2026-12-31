'把 shell 结果和绑定记录折成一个会话的变更请求绑定'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy from ...内核.会话 import 插件记录工具
lazy from ...基础设施.通用工具 import 是否整值数
lazy from ...会话.会话投影 import 投影定义
if 仅类型检查:
    from ...内核.会话 import 会话事件

lazy from .类型 import 绑定记录,来源,动作,网址来源
lazy from .命令 import 命令工具

绑定网址=re.compile(r'^https?://\S+$',re.ASCII)

__all__=['变更请求投影','投影工具']

外壳工具=frozenset(('bash','pwsh'))


class 投影工具:
    '变更请求绑定的折叠、校验与视图'

    @staticmethod
    def 初态(_头:object=None)->dict:
        '空的宿主投影。注册表会把会话头传进来'
        return {'pending':[],'bindings':[],'pushes':[]}

    @staticmethod
    def 读取绑定(状态:dict)->list:
        '客户端看到的就是绑定数组。等待中的调用和推送变化时它保持同一引用'
        return 状态['bindings']

    @staticmethod
    def 校验绑定(绑定值:object)->dict:
        '一条绑定。多出来的键拒绝'
        if not isinstance(绑定值,dict) or set(绑定值.keys())!={'url','origin','dismissed'}:
            raise ValueError('invalid binding')
        if not isinstance(绑定值['url'],str) or 绑定值['origin'] not in 来源 or not isinstance(绑定值['dismissed'],bool):
            raise ValueError('invalid binding')
        return {'url':绑定值['url'],'origin':绑定值['origin'],'dismissed':绑定值['dismissed']}

    @staticmethod
    def 校验绑定表(绑定数组:object)->list:
        '绑定数组。视图模式和状态里的 bindings 都用它'
        if not isinstance(绑定数组,list):
            raise ValueError('bindings 必须是数组')
        return [投影工具.校验绑定(绑定项) for 绑定项 in 绑定数组]

    @staticmethod
    def 校验序号(序号值:object)->int:
        '非负整数。布尔不算'
        if not 是否整值数(序号值) or 序号值<0:
            raise ValueError('invalid seq')
        return int(序号值)

    @staticmethod
    def 校验状态(状态值:object)->dict:
        '折叠状态。恢复检查点时由注册表调用'
        if not isinstance(状态值,dict) or set(状态值.keys())!={'pending','bindings','pushes'}:
            raise ValueError('forge 变更请求状态必须是对象')
        if not isinstance(状态值['pending'],list) or not isinstance(状态值['pushes'],list):
            raise ValueError('forge 变更请求状态无效')
        待定=[]
        for 待定项 in 状态值['pending']:
            if not isinstance(待定项,dict) or set(待定项.keys())!={'callId','urls','pushes','named'}:
                raise ValueError('invalid pending command')
            if not isinstance(待定项['callId'],str) or not isinstance(待定项['pushes'],bool):
                raise ValueError('invalid pending command')
            if 待定项['urls'] is not None and 待定项['urls'] not in 网址来源:
                raise ValueError('invalid pending command')
            if not isinstance(待定项['named'],list) or any(not isinstance(网址,str) for 网址 in 待定项['named']):
                raise ValueError('invalid pending command')
            待定.append({'callId':待定项['callId'],'urls':待定项['urls'],'pushes':待定项['pushes'],'named':list(待定项['named'])})
        推送=[]
        for 推送项 in 状态值['pushes']:
            if not isinstance(推送项,dict) or set(推送项.keys())!={'remote','branch','seq'}:
                raise ValueError('invalid push')
            if not isinstance(推送项['remote'],str) or not isinstance(推送项['branch'],str):
                raise ValueError('invalid push')
            推送.append({'remote':推送项['remote'],'branch':推送项['branch'],'seq':投影工具.校验序号(推送项['seq'])})
        return {'pending':待定,'bindings':投影工具.校验绑定表(状态值['bindings']),'pushes':推送}

    @staticmethod
    def 应用(状态:dict,事件:会话事件)->dict:
        """bash 或 pwsh 里的 gh pr create/view/edit/checkout 和 git push 先挂起，直到第一个结果。
        工具执行失败什么都不绑。turn/end 丢掉没有结果的调用。绑定记录负责绑定、恢复和隐藏"""
        类型=事件.类型
        if 类型=='tool/call':
            return 投影工具.应用调用(状态,事件.数据)
        if 类型=='tool/result':
            return 投影工具.应用结果(状态,事件.数据,事件.序号)
        if 类型=='turn/end':
            if len(状态['pending'])==0:
                return 状态
            下一=dict(状态)
            下一['pending']=[]
            return 下一
        return 投影工具.应用记录(状态,事件)

    @staticmethod
    def 应用调用(状态:dict,调用:dict)->dict:
        '只挂起带 command 的 bash 与 pwsh'
        if 调用['name'] not in 外壳工具:
            return 状态
        命令=命令工具.读取命令(调用['arguments'])
        证据=None if 命令 is None else 命令工具.命令证据(命令)
        if 证据 is None:
            return 状态
        待定={'callId':调用['callId'],'urls':证据['urls'],'pushes':证据['pushes'],'named':list(证据['named'])}
        下一=dict(状态)
        下一['pending']=list(状态['pending'])+[待定]
        return 下一

    @staticmethod
    def 应用结果(状态:dict,结果:dict,序号:int)->dict:
        '只认这个调用的第一个结果。失败只把它从等待表拿掉'
        调用标识=结果['message']['toolCallId']
        待定=None
        for 待定项 in 状态['pending']:
            if 待定项['callId']==调用标识:
                待定=待定项
                break
        if 待定 is None:
            return 状态
        剩余=[待定项 for 待定项 in 状态['pending'] if 待定项 is not 待定]
        if 结果['message'].get('isError') is True:
            下一=dict(状态)
            下一['pending']=剩余
            return 下一
        #成功时按证据绑网址，推送记到这次事件的序号
        文本块=[]
        for 内容块 in 结果['message']['content']:
            if isinstance(内容块,dict) and 内容块.get('type')=='text':
                文本块.append(内容块['text'])
        文本='\n'.join(文本块)
        if 待定['urls']=='created':
            印出=命令工具.收集变更请求网址(文本)
        else:
            印出=命令工具.自身变更请求网址(文本)
        if 待定['urls'] is None:
            绑定=状态['bindings']
        else:
            绑定=投影工具.绑上(状态['bindings'],list(待定['named'])+印出,待定['urls'])
        if 待定['pushes']:
            推送=投影工具.记录推送(状态['pushes'],命令工具.收集推送分支(文本),序号)
        else:
            推送=状态['pushes']
        return {'pending':剩余,'bindings':绑定,'pushes':推送}

    @staticmethod
    def 应用记录(状态:dict,事件:会话事件)->dict:
        'track 恢复隐藏项。discover 和 reference 不恢复'
        #先找到同一条变更请求；动作或网址不认识就不动
        记录=插件记录工具.解析插件记录(事件)
        if 记录 is None or 记录['type']!=绑定记录:
            return 状态
        数据=记录['data']
        if not isinstance(数据,dict):
            return 状态
        动作名=数据.get('action')
        网址=数据.get('url')
        if 动作名 not in 动作 or not isinstance(网址,str) or 绑定网址.fullmatch(网址) is None:
            return 状态
        下标=-1
        匹配绑定=None
        位置=0
        for 绑定 in 状态['bindings']:
            if 命令工具.同一变更请求网址(绑定['url'],网址):
                下标=位置
                匹配绑定=绑定
                break
            位置+=1
        #reference 和 discover 不恢复已隐藏的；track 恢复，dismiss 隐藏
        if 动作名=='reference':
            if 匹配绑定 is None:
                return 投影工具.换绑定(状态,投影工具.绑上(状态['bindings'],[网址],'referenced'))
            return 状态
        if 动作名=='discover':
            if 匹配绑定 is None:
                return 投影工具.换绑定(状态,投影工具.绑上(状态['bindings'],[网址],'discovered'))
            return 状态
        if 动作名=='track':
            if 匹配绑定 is None:
                return 投影工具.换绑定(状态,投影工具.绑上(状态['bindings'],[网址],'tracked'))
            if 匹配绑定['dismissed']:
                return 投影工具.换绑定(状态,投影工具.替换(状态['bindings'],下标,{'url':匹配绑定['url'],'origin':匹配绑定['origin'],'dismissed':False}))
            return 状态
        if 动作名=='dismiss':
            if 匹配绑定 is not None and not 匹配绑定['dismissed']:
                return 投影工具.换绑定(状态,投影工具.替换(状态['bindings'],下标,{'url':匹配绑定['url'],'origin':匹配绑定['origin'],'dismissed':True}))
            return 状态
        raise ValueError('绑定记录的动作名不认识：'+repr(动作名))

    @staticmethod
    def 换绑定(状态:dict,绑定:list)->dict:
        '只换绑定数组'
        if 绑定 is 状态['bindings']:
            return 状态
        下一=dict(状态)
        下一['bindings']=绑定
        return 下一

    @staticmethod
    def 绑上(绑定表:list,网址表:list,来源名:str)->list:
        '追加还没有的网址。没有新的就返回原数组'
        下一=绑定表
        for 网址 in 网址表:
            if not any(命令工具.同一变更请求网址(现有绑定['url'],网址) for 现有绑定 in 下一):
                if 下一 is 绑定表:
                    下一=list(绑定表)
                下一.append({'url':网址,'origin':来源名,'dismissed':False})
        return 下一

    @staticmethod
    def 替换(绑定表:list,下标:int,新绑定:dict)->list:
        '换成一条新绑定，不改原数组'
        下一=list(绑定表)
        下一[下标]=新绑定
        return 下一

    @staticmethod
    def 记录推送(原有推送:list,新的:list,序号:int)->list:
        '把这次报告的分支挪到末尾，序号用报告它的事件'
        if len(新的)==0:
            return 原有推送
        保留=[原有项 for 原有项 in 原有推送 if not any(原有项['remote']==新推送['remote'] and 原有项['branch']==新推送['branch'] for 新推送 in 新的)]
        追加=[{'remote':新推送['remote'],'branch':新推送['branch'],'seq':序号} for 新推送 in 新的]
        return 保留+追加


变更请求投影=投影定义(
    'forgeChangeRequests',3,投影工具.校验状态,投影工具.初态,投影工具.应用,投影工具.读取绑定,投影工具.校验绑定表,
)
