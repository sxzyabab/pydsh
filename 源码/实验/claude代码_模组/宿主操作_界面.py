'$.ui.* 与 $.prompt.submit：日志、提示条、窗格、提问与提示投递'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...模型后端.llm import 消息工具
lazy from ...交互.用户提问 import 提问请求
lazy from .值 import 值工具
if 仅类型检查:
    from .宿主环境 import 宿主操作环境

__all__=['创建界面操作']

def 创建界面操作(环境:宿主操作环境)->dict:
    '界面与提示相关的一组操作。环境是宿主操作环境'
    上下文=环境.上下文

    def 界面日志(输入:object,操作上下文:dict):
        '$.ui.log 写到宿主日志'
        字段=值工具.记录(输入)
        日志行=操作上下文['mod']['name']+'：'+值工具.要求字符串(字段.get('text'),'$.ui.log text')
        if 字段.get('to')=='debug':
            上下文.日志.调试(日志行)
        else:
            上下文.日志.信息(日志行)

    def 提示条(输入:object,操作上下文:dict):
        '$.ui.toast 写到宿主日志'
        上下文.日志.信息(操作上下文['mod']['name']+'（提示）：'+值工具.要求字符串(值工具.记录(输入).get('text'),'$.ui.toast text'))

    def 界面状态(输入:object,操作上下文:dict):
        '$.ui.status'
        文本=值工具.记录(输入).get('text')
        if 文本 is None:
            上下文.日志.信息(操作上下文['mod']['name']+'（状态）：（已清除）')
        else:
            上下文.日志.信息(操作上下文['mod']['name']+'（状态）：'+值工具.要求字符串(文本,'$.ui.status text'))

    def 作废(输入:object,操作上下文:dict):
        '$.ui.invalidate'
        环境.重画(操作上下文['binding'].get('agent'))

    def 打开窗格(输入:object,操作上下文:dict)->dict:
        '不放窗格。模组可以改画到条带'
        环境.重画(操作上下文['binding'].get('agent'))
        return {'id':值工具.要求字符串(值工具.记录(输入).get('id'),'$.ui.open id'),'isPlaced':False,'reason':'这个宿主不放窗格；请画在 AbovePrompt'}

    def 关闭窗格(输入:object,操作上下文:dict):
        '$.ui.close'
        环境.重画(操作上下文['binding'].get('agent'))

    def 窗格(输入:object,操作上下文:dict)->list:
        '$.ui.panes'
        return []

    def 询问(输入:object,操作上下文:dict)->object:
        '$.ui.ask'
        智能体=环境.要求智能体(操作上下文,'ui.ask')
        提问=环境.获取服务('userQuestions')
        if 提问 is None:
            raise RuntimeError('$.ui.ask 需要用户提问服务，这次部署没有装上')
        字段=值工具.记录(输入)
        标签=字段.get('options')
        选项列表=None
        if isinstance(标签,(list,tuple)):
            选项列表=[{'label':值工具.要求字符串(标签项,'$.ui.ask option')} for 标签项 in 标签]
        题目={
            'id':'answer',#固定题号
            'question':值工具.要求字符串(字段.get('question'),'$.ui.ask question'),
        }
        if isinstance(字段.get('header'),str):
            题目['header']=字段['header']
        if 选项列表 is not None:
            题目['options']=选项列表
        if 字段.get('multiSelect') is True:
            题目['multiSelect']=True
        答案=提问.提问(提问请求.从原始({'questions':[题目],'agent':智能体}))
        各项=答案.get('answers') if isinstance(答案,dict) else None
        #人关掉就失败；自定义文本优先，空字符串也算
        if not isinstance(各项,(list,tuple)) or len(各项)==0:
            raise RuntimeError('$.ui.ask：用户关掉了这个问题')
        第一题=各项[0]
        if isinstance(第一题,dict) and 第一题.get('custom') is not None:
            return 第一题['custom']
        选中=第一题.get('selected') if isinstance(第一题,dict) else None
        if not isinstance(选中,(list,tuple)):
            选中=[]
        return ', '.join(str(一段) for 一段 in 选中)

    def 提交提示(输入:object,操作上下文:dict)->dict:
        '$.prompt.submit'
        智能体=环境.要求智能体(操作上下文,'prompt.submit')
        字段=值工具.记录(输入)
        正文=值工具.要求字符串(字段.get('text'),'$.prompt.submit text')
        if 字段.get('asUser') is True:#当成用户自己的话
            装框=正文
        else:
            装框='来自模组 "'+操作上下文['mod']['name']+'" 的消息：\n'+正文
        消息=消息工具.创建用户消息({'content':[{'type':'text','text':装框}],'source':{'kind':'user'}})
        已提交=环境.选项.get('submitted')
        if 已提交 is not None:
            已提交(消息['id'],操作上下文['mod']['name'])#供 prompt.submit 认来源
        智能体.后续(消息)
        return {'text':装框}

    return {
        'ui.log':界面日志,
        'ui.toast':提示条,
        'ui.status':界面状态,
        'ui.invalidate':作废,
        'ui.open':打开窗格,
        'ui.close':关闭窗格,
        'ui.panes':窗格,
        'ui.ask':询问,
        'prompt.submit':提交提示,
    }
