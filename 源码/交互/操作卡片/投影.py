'从已记录的 propose_action 调用恢复提案，从插件记录恢复决定，并定义决定阶段的公共名字'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import json
from dataclasses import dataclass as 数据类
from ...模型后端.llm import 标识构造工具
from ...内核.会话 import 插件记录工具
from ...工具.值 import 解析数据类,字段,任意json,是否json值
from ...基础设施.通用工具 import 是否有限数,是否整值数
from ...会话.会话投影 import 投影定义
if 仅类型检查:
    from ...内核.会话 import 会话事件

__all__=[
    '提议动作','操作卡片投影','会话序号',
    '关闭动词','关闭阶段','替换阶段','推导阶段','终态阶段','字段问题',
]

提议动作='propose_action'
关闭动词='dismiss'
关闭阶段='dismissed'
替换阶段='replaced'
推导阶段=(替换阶段,)#由日志派生，不能单独记录
终态阶段=(关闭阶段,)+推导阶段


def 会话序号(值:object)->int:
    '接纳非负整数为会话日志序号。内核.会话 未导出 SessionSeq'
    if not 是否整值数(值) or 值<0:
        raise TypeError('会话序号必须是非负整数，实际为 '+str(值))
    return int(值)

################################ 校验结果 ################################

@解析数据类(错误=ValueError)
class 字段问题:
    '校验失败的一条。路径是字段段，消息说明这一条为什么失败'
    路径:tuple[任意json,...]=字段(键名='path')
    消息:任意json=字段(键名='message')

    @classmethod
    def 从原始(类,项:object)->字段问题:
        '收下种类模式交回的一条问题。种类按线协议给 path 与 message 两个键'
        return 类.解析({'path':list(项['path']),'message':项['message']})

    @staticmethod
    def 拼成说明(问题列表:list)->str:
        '把种类模式的失败说成模型能改的字段路径'
        if len(问题列表)==0:
            return 'details 非法'
        片段=[]
        for 项 in 问题列表:
            路径=['details']+[str(段) for 段 in 项.路径]
            片段.append('.'.join(路径)+': '+项.消息)
        return 'details 非法：'+'; '.join(片段)

@数据类(frozen=True)
class 校验通过:
    '校验成功后收下的值'
    数据:object

@数据类(frozen=True)
class 校验失败:
    '校验失败。问题按字段路径逐条说明'
    问题:tuple

################################ 投影单元 ################################

class 操作卡片投影:
    '''actionCards 单元：成功的 propose_action 至多每轮收一张，更新的卡片替换尚未开始的旧卡片。

    检查点状态是落盘记录，界面线路值是 类型.操作卡片视图，两者都保持线协议键的 dict。'''
    键='actionCards'
    版本=2

    @classmethod
    def 定义(类)->投影定义:
        '交给会话投影注册表的单元定义。view 同时是界面拿到的线路值'
        return 投影定义(
            类.键,类.版本,类.校验状态,类.初态,类.应用,类.取出视图,类.解析视图,
        )

    @classmethod
    def 初态(类,_会话头:object|None=None,继承事件数:object=0)->dict:
        '空日志的检查点状态'
        return {
            'inheritedEventCount':会话序号(继承事件数),
            'view':{'proposals':{},'decisions':{}},
            'calls':{},
            'admittedTurn':None,
            'pendingStatus':{},
            'queued':0,
        }

    @classmethod
    def 应用(类,状态:dict,事件:会话事件)->dict:
        '成功的 propose_action 至多每轮收一张；更新的卡片替换尚未开始的旧卡片'
        #序号早于继承水位的事件已经折进初态
        if 事件.序号<状态['inheritedEventCount']:
            return 状态
        类型=事件.类型
        #新回合丢掉还没有结果的调用
        if 类型=='turn/start':
            if len(状态['calls'])==0:
                return 状态
            下一=dict(状态)
            下一['calls']={}
            return 下一
        #拼进下一回合时改排队条数
        if 类型=='agent/inbox/spliced':
            if 事件.数据['target']!='next-turn':
                return 状态
            数据=事件.数据
            移除=数据['removedCount'] if 'removedCount' in 数据 and 数据['removedCount'] is not None else 0
            下一=dict(状态)
            下一['queued']=max(0,状态['queued']-移除+len(数据['inserted']))
            return 下一
        #卡片来源的用户消息清掉已送达的待报
        if 类型=='user/message':
            if 事件.数据['source']['kind']!='action-cards':
                return 状态
            通过=事件.数据['source']['through']
            下一=dict(状态)
            下一['pendingStatus']={键:序号 for 键,序号 in 状态['pendingStatus'].items() if 序号>通过}
            return 下一
        #参数合法的 propose_action 先留在本轮调用表
        if 类型=='tool/call':
            if 事件.数据['name']!=提议动作:
                return 状态
            try:
                原始=json.loads(事件.数据['arguments'])
            except (TypeError,ValueError):#模型写坏的 JSON 不成卡片
                return 状态
            解析=类._校验参数(原始)
            if isinstance(解析,校验失败):
                return 状态
            调用=dict(状态['calls'])
            调用[事件.数据['callId']]={'turn':事件.数据['turn'],**解析.数据}
            下一=dict(状态)
            下一['calls']=调用
            return 下一
        #本轮调用有结果时，失败或本轮已收过只删除，否则收进提案
        if 类型=='tool/result':
            调用标识值=事件.数据['message']['toolCallId']
            if 调用标识值 not in 状态['calls']:
                return 状态
            调用=状态['calls'][调用标识值]
            剩余={键:项 for 键,项 in 状态['calls'].items() if 键!=调用标识值}
            消息=事件.数据['message']
            if ('isError' in 消息 and 消息['isError'] is True) or 状态['admittedTurn']==调用['turn']:
                下一=dict(状态)
                下一['calls']=剩余
                return 下一
            决定=dict(状态['view']['decisions'])
            for 较早 in 状态['view']['proposals'].values():
                if 较早['callId'] not in 决定:
                    决定[较早['callId']]={'callId':较早['callId'],'action':较早['action'],'phase':替换阶段}
            提案=dict(状态['view']['proposals'])
            提案[调用标识值]={'callId':调用标识值,**调用}
            下一=dict(状态)
            下一['calls']=剩余
            下一['admittedTurn']=调用['turn']
            下一['view']={'proposals':提案,'decisions':决定}
            return 下一
        #插件决定写入决定表，序号留给下一步通知
        记录=插件记录工具.解析插件记录(事件)
        if 记录 is None or 记录['type']!='plugin:action-cards/decision':
            return 状态
        决定=类._校验决定(记录['data'])
        if isinstance(决定,校验失败):
            return 状态
        决定表=dict(状态['view']['decisions'])
        决定表[决定.数据['callId']]=决定.数据
        待报=dict(状态['pendingStatus'])
        待报[决定.数据['callId']]=事件.序号
        下一=dict(状态)
        下一['view']={'proposals':状态['view']['proposals'],'decisions':决定表}
        下一['pendingStatus']=待报
        return 下一

    @classmethod
    def 校验状态(类,值:object)->dict:
        '校验检查点状态。view 同时是界面线路值'
        #对象和继承条数不合法时直接失败
        if not isinstance(值,dict):
            raise ValueError('操作卡片状态必须是对象')
        if 'inheritedEventCount' not in 值 or not 类._是非负整数(值['inheritedEventCount']):
            raise ValueError('inheritedEventCount 必须是非负整数')
        #view 和两张映射先过结构校验
        视图=类._校验视图(值['view'] if 'view' in 值 else None)
        if isinstance(视图,校验失败):
            raise ValueError('操作卡片视图非法')
        if 'calls' not in 值 or not isinstance(值['calls'],dict):
            raise ValueError('操作卡片映射非法')
        if 'pendingStatus' not in 值 or not isinstance(值['pendingStatus'],dict):
            raise ValueError('操作卡片映射非法')
        #待决调用按提案解析，待报序号必须是有限数
        调用表={}
        for 键,项 in 值['calls'].items():
            解析=类._校验提案(项,False)
            if isinstance(解析,校验失败):
                raise ValueError('待决调用非法')
            调用表[键]=解析.数据
        待报={}
        for 键,项 in 值['pendingStatus'].items():
            if not 是否有限数(项):
                raise ValueError('待决状态序号必须是数字')
            待报[键]=项
        #admittedTurn 与 queued 合法后交回规范化状态
        接纳轮次=值['admittedTurn'] if 'admittedTurn' in 值 else None
        if 接纳轮次 is not None and not 类._是整数(接纳轮次):
            raise ValueError('admittedTurn 必须是整数或 null')
        if 'queued' not in 值 or not 类._是非负整数(值['queued']):
            raise ValueError('queued 必须是非负整数')
        return {
            'inheritedEventCount':会话序号(值['inheritedEventCount']),
            'view':视图.数据,
            'calls':调用表,
            'admittedTurn':None if 接纳轮次 is None else int(接纳轮次),
            'pendingStatus':待报,
            'queued':int(值['queued']),
        }

    @classmethod
    def 解析视图(类,值:object)->dict:
        '视图模式被注册表当成函数调用，失败则抛出'
        结果=类._校验视图(值)
        if isinstance(结果,校验失败):
            raise ValueError('操作卡片视图非法')
        return 结果.数据

    @classmethod
    def 取出视图(类,状态:dict)->dict:
        '界面线路值就是当前状态里的 view'
        return 状态['view']

    #============================== 字段校验 ==============================
    @classmethod
    def _校验字段(类,值:object)->校验通过|校验失败:
        '种类自定义的 JSON 对象'
        if not isinstance(值,dict):
            return 校验失败((字段问题((),'应为对象'),))
        for 键,项 in 值.items():
            if not isinstance(键,str) or not 是否json值(项):
                return 校验失败((字段问题((键,),'应为 json 值'),))
        return 校验通过(dict(值))

    @classmethod
    def _校验参数(类,值:object)->校验通过|校验失败:
        'propose_action 的参数。空白标题或说明不成卡片'
        if not isinstance(值,dict):
            return 校验失败((字段问题((),'应为对象'),))
        收集=[]
        动作=值['action'] if 'action' in 值 else None
        if not 类._是非空串(动作):
            收集.append(字段问题(('action',),'不能为空'))
        标题=类._是正文字(值['title'] if 'title' in 值 else None)
        if 标题 is None:
            收集.append(字段问题(('title',),'不能为空'))
        说明=类._是正文字(值['brief'] if 'brief' in 值 else None)
        if 说明 is None:
            收集.append(字段问题(('brief',),'不能为空'))
        细节=类._校验字段(值['details'] if 'details' in 值 else None)
        if isinstance(细节,校验失败):
            收集.extend(细节.问题)
        if len(收集)>0:
            return 校验失败(tuple(收集))
        return 校验通过({
            'action':动作,
            'title':标题,
            'brief':说明,
            'details':细节.数据,
        })

    @classmethod
    def _校验提案(类,值:object,要调用标识:bool=True)->校验通过|校验失败:
        '一张提案。调用记录可以先不带 callId'
        if not isinstance(值,dict):
            return 校验失败((字段问题((),'应为对象'),))
        允许={'turn','action','title','brief','details'}
        if 要调用标识:
            允许={'callId','turn','action','title','brief','details'}
        if any(键 not in 允许 for 键 in 值):
            return 校验失败((字段问题((),'不认识的键'),))
        收集=[]
        调用=None
        调用号=值['callId'] if 'callId' in 值 else None
        if 要调用标识:
            if not 类._是非空串(调用号):
                收集.append(字段问题(('callId',),'不能为空'))
            else:
                调用=标识构造工具.调用标识(调用号)
        轮次=值['turn'] if 'turn' in 值 else None
        if not 类._是非负整数(轮次):
            收集.append(字段问题(('turn',),'应为非负整数'))
        动作=值['action'] if 'action' in 值 else None
        标题=值['title'] if 'title' in 值 else None
        说明=值['brief'] if 'brief' in 值 else None
        if not (类._是非空串(动作) and 类._是非空串(标题) and 类._是非空串(说明)):
            收集.append(字段问题((),'应为非空字符串'))
        细节=类._校验字段(值['details'] if 'details' in 值 else None)
        if isinstance(细节,校验失败):
            收集.extend(细节.问题)
        if len(收集)>0:
            return 校验失败(tuple(收集))
        数据={
            'turn':int(轮次),
            'action':动作,
            'title':标题,
            'brief':说明,
            'details':细节.数据,
        }
        if 要调用标识:
            数据['callId']=调用
        return 校验通过(数据)

    @classmethod
    def _校验决定(类,值:object)->校验通过|校验失败:
        '一张已记录的决定'
        if not isinstance(值,dict):
            return 校验失败((字段问题((),'应为对象'),))
        允许={'callId','action','phase','data'}
        if any(键 not in 允许 for 键 in 值):
            return 校验失败((字段问题((),'不认识的键'),))
        调用号=值['callId'] if 'callId' in 值 else None
        动作=值['action'] if 'action' in 值 else None
        阶段=值['phase'] if 'phase' in 值 else None
        if not (类._是非空串(调用号) and 类._是非空串(动作) and 类._是非空串(阶段)):
            return 校验失败((字段问题((),'应为非空字符串'),))
        数据={'callId':标识构造工具.调用标识(调用号),'action':动作,'phase':阶段}
        if 'data' in 值 and 值['data'] is not None:
            细节=类._校验字段(值['data'])
            if isinstance(细节,校验失败):
                return 细节
            数据['data']=细节.数据
        return 校验通过(数据)

    @classmethod
    def _校验视图(类,值:object)->校验通过|校验失败:
        '客户端看到的提案表和决定表'
        if not isinstance(值,dict):
            return 校验失败((字段问题((),'应为视图'),))
        if 'proposals' not in 值 or not isinstance(值['proposals'],dict):
            return 校验失败((字段问题((),'应为视图'),))
        if 'decisions' not in 值 or not isinstance(值['decisions'],dict):
            return 校验失败((字段问题((),'应为视图'),))
        提案={}
        for 键,项 in 值['proposals'].items():
            解析=类._校验提案(项,True)
            if isinstance(解析,校验失败):
                return 解析
            提案[键]=解析.数据
        决定={}
        for 键,项 in 值['decisions'].items():
            解析=类._校验决定(项)
            if isinstance(解析,校验失败):
                return 解析
            决定[键]=解析.数据
        return 校验通过({'proposals':提案,'decisions':决定})

    @staticmethod
    def _是正文字(值:object)->str|None:
        '去掉空白后仍有字符的字符串，返回去掉空白的文本'
        if not isinstance(值,str):
            return None
        文本=值.strip()
        if len(文本)==0:
            return None
        return 文本

    @staticmethod
    def _是非空串(值:object)->bool:
        '长度至少为一的字符串'
        return isinstance(值,str) and len(值)>=1

    @staticmethod
    def _是非负整数(值:object)->bool:
        '非负整数，拒绝布尔'
        return 是否整值数(值) and 值>=0

    @staticmethod
    def _是整数(值:object)->bool:
        '任意整数，拒绝布尔'
        return 是否整值数(值)
