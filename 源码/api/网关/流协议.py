'网关自有 Remote 流与事件结果的线路报文'
from __future__ import annotations
lazy import json
lazy from collections.abc import Callable as 可调用
lazy from ...类型化远程调用.协议 import 远程json工具,协议消息错误,远程错误

__all__=[
    '远程流复用路径','远程事件流端点','远程事件结果端点','远程事件流载荷','远程事件流就绪',
    '进程内事件中心','流协议工具',
]

远程流复用路径='/api/remote.mux'#全部 Remote 流的 WebSocket 路径
远程事件流端点='$events'#转发事件的逻辑流
远程事件结果端点='$events/result'#瀑布结果的一元端点
远程事件流载荷={'args':{}}#打开转发事件流的空载荷
远程事件流就绪={'type':'ready'}#宿主事件源就绪

class 进程内事件中心:
    '本进程事件名到监听器的表。没有浏览器连接时网关直接投递'
    监听表={}

    @classmethod
    def 订(类,事件:str,监听器:可调用)->可调用:
        '登记一个本进程监听。返回拆除器'
        监听表=类.监听表.setdefault(事件,[])
        监听表.append(监听器)
        def 拆除():
            '摘掉这一份'
            if 监听器 in 监听表:
                监听表.remove(监听器)
        return 拆除

    @classmethod
    def 投递(类,事件:str,参数:list):
        '把参数交给这一事件当前的监听器'
        for 监听器 in list(类.监听表.get(事件,())):#投递途中拆除也不能漏掉已经在场的
            监听器(*参数)

class 流协议工具:
    'Remote 事件结果与流报文的结构校验、投影和解析'

    @staticmethod
    def _精确键(对象:object,期望:list)->bool:
        '自有键恰好等于期望'
        if type(对象) is not dict:
            return False
        if len(对象)!=len(期望):
            return False
        for 期望键 in 期望:
            if 期望键 not in 对象:
                return False
        return True

    @staticmethod
    def _合法标识(标识文本:object)->bool:
        '非空字符串'
        return isinstance(标识文本,str) and len(标识文本)>0

    @staticmethod
    def 是否远程事件标识(标识文本:object)->bool:
        '非空事件关联标识'
        return 流协议工具._合法标识(标识文本)

    @staticmethod
    def 是否远程事件客户端标识(标识文本:object)->bool:
        '非空事件流代际标识'
        return 流协议工具._合法标识(标识文本)

    @staticmethod
    def 是否远程事件智能体标识(标识文本:object)->bool:
        '非空智能体标识'
        return 流协议工具._合法标识(标识文本)

    @staticmethod
    def _字符串属性(对象:object,属性名:str)->str|None:
        '错误对象或错误字段字典上的字符串属性。没有或不是字符串则 None'
        if 对象 is None:
            return None
        if isinstance(对象,dict):
            候选=对象.get(属性名)
        else:
            候选=getattr(对象,属性名,None)
        if isinstance(候选,str):
            return 候选
        return None

    @staticmethod
    def 解析远程事件结果(结果载荷:object)->dict:
        '解析 $events/result 载荷'
        if (type(结果载荷) is not dict
                or not 流协议工具._精确键(结果载荷,['clientId','eventId','outcome'])
                or not 流协议工具.是否远程事件客户端标识(结果载荷['clientId'])
                or not 流协议工具.是否远程事件标识(结果载荷['eventId'])
                or type(结果载荷['outcome']) is not dict):
            raise 协议消息错误('网关：Remote 事件结果非法')
        结局=结果载荷['outcome']

        #next 原样交还。result 可以不带 value。rejected 只收 name 与 message
        if 结局.get('kind')=='next' and 流协议工具._精确键(结局,['kind']):
            return {'clientId':结果载荷['clientId'],'eventId':结果载荷['eventId'],'outcome':{'kind':'next'}}
        if 结局.get('kind')=='result' and (流协议工具._精确键(结局,['kind']) or 流协议工具._精确键(结局,['kind','value'])):
            if 'value' in 结局 and not 远程json工具.是否远程json值(结局['value']):
                raise 协议消息错误('网关：Remote 事件结果非法')
            if 'value' in 结局:
                结局体={'kind':'result','value':结局['value']}
            else:
                结局体={'kind':'result'}
            return {'clientId':结果载荷['clientId'],'eventId':结果载荷['eventId'],'outcome':结局体}
        if 结局.get('kind')=='rejected' and 流协议工具._精确键(结局,['kind','error']):
            错误=结局['error']
            if (type(错误) is not dict
                    or not ('name' in 错误 and 'message' in 错误)
                    or any(字段名 not in ('name','message','code','details') for 字段名 in 错误)
                    or not isinstance(错误.get('name'),str)
                    or 错误['name']==''
                    or not isinstance(错误.get('message'),str)
                    or ('code' in 错误 and not isinstance(错误['code'],str))
                    or ('details' in 错误 and not 远程json工具.是否远程json值(错误['details']))):
                raise 协议消息错误('网关：Remote 事件拒绝非法')
            拒绝体={'name':错误['name'],'message':错误['message']}
            if isinstance(错误.get('code'),str):
                拒绝体['code']=错误['code']
            if 'details' in 错误:
                拒绝体['details']=错误['details']
            return {
                'clientId':结果载荷['clientId'],
                'eventId':结果载荷['eventId'],
                'outcome':{'kind':'rejected','error':拒绝体},
            }
        raise 协议消息错误('网关：Remote 事件结果非法')

    @staticmethod
    def 投影远程事件请求(请求对象:object,主体:object)->dict:
        '去掉 waterfall 请求上的 agent 与 signal'
        if type(请求对象) is not dict or 'agent' not in 请求对象 or 请求对象['agent'] is not 主体:
            raise TypeError('网关：Remote 事件请求必须直接带上其作用域 Agent')
        请求={}
        for 字段名 in 请求对象:
            if 字段名=='agent' or 字段名=='signal':
                continue
            if not isinstance(字段名,str):
                raise TypeError('网关：Remote 事件请求含有非 JSON 属性')
            请求[字段名]=请求对象[字段名]
        if not 远程json工具.是否远程json值(请求):
            raise TypeError('网关：Remote 事件请求不是无损 JSON 数据')
        return {'request':请求}

    @staticmethod
    def 投影远程事件拒绝(原因:object)->dict:
        '投影为稳定 JSON 拒绝字段'
        记录=原因 if 原因 is not None and not isinstance(原因,(str,bytes,bool,int,float)) else None#只有对象才读字段
        名称=流协议工具._字符串属性(记录,'name')
        if 名称 is None:#缺 name 时用 JS 的 Error
            名称='Error'
        消息=流协议工具._字符串属性(记录,'message')
        if 消息 is None:
            消息=str(原因)#对应 JS 的 String(reason)
        错误码=流协议工具._字符串属性(记录,'code')
        细节=None
        if 记录 is not None:
            if isinstance(记录,dict):
                细节=记录.get('details')
            else:
                细节=getattr(记录,'details',None)
        结果={'name':名称,'message':消息}
        if 错误码 is not None:
            结果['code']=错误码
        if 细节 is not None and 远程json工具.是否远程json值(细节):
            结果['details']=细节
        return 结果

    @staticmethod
    def 还原远程事件拒绝(拒绝:dict)->远程错误:
        '把线路拒绝还原成异常'
        码=拒绝['code'] if 'code' in 拒绝 else 'gateway/internal'#缺 code 时用内部错误
        细节=拒绝['details'] if 'details' in 拒绝 else {}
        错误=远程错误(码,拒绝['message'],细节)
        错误.name=拒绝['name']
        return 错误

    @staticmethod
    def _解析报文(文本:str,校验:可调用)->dict:
        '解析一条 JSON 对象报文'
        try:
            解码=json.loads(文本)
        except json.JSONDecodeError as 原因:
            raise 协议消息错误('网关：Remote 流消息不是 JSON') from 原因
        if type(解码) is not dict:
            raise 协议消息错误('网关：Remote 流消息必须是对象')
        return 校验(解码)#先确认是对象，再查字段

    @staticmethod
    def 解析远程流客户端报文(文本:str)->dict:
        '解析浏览器到宿主的一条文本报文'
        def 校验(报文:dict)->dict:
            '只收 cancel、end、item 和 open'
            if 报文.get('type') in ('cancel','end') and 流协议工具._精确键(报文,['type','streamId']) and 流协议工具._合法标识(报文.get('streamId')):
                return 报文
            if (报文.get('type')=='item'
                    and (流协议工具._精确键(报文,['type','streamId']) or 流协议工具._精确键(报文,['type','streamId','value']))
                    and 流协议工具._合法标识(报文.get('streamId'))
                    and ('value' not in 报文 or 远程json工具.是否远程json值(报文.get('value')))):
                return 报文
            if (报文.get('type')=='open'
                    and 流协议工具._精确键(报文,['type','streamId','endpoint','payload'])
                    and 流协议工具._合法标识(报文.get('streamId'))
                    and isinstance(报文.get('endpoint'),str)
                    and len(报文['endpoint'])>0):
                return 报文
            raise 协议消息错误('网关：Remote 流客户端消息非法')
        return 流协议工具._解析报文(文本,校验)

    @staticmethod
    def 解析远程流服务端报文(文本:str)->dict:
        '解析宿主到浏览器的一条文本报文'
        def 校验(报文:dict)->dict:
            '只收 item、end 和 error'
            if (报文.get('type')=='item'
                    and (流协议工具._精确键(报文,['type','streamId']) or 流协议工具._精确键(报文,['type','streamId','value']))
                    and 流协议工具._合法标识(报文.get('streamId'))):
                return 报文
            if 报文.get('type')=='end' and 流协议工具._精确键(报文,['type','streamId']) and 流协议工具._合法标识(报文.get('streamId')):
                return 报文
            错误=报文.get('error')
            if (报文.get('type')=='error'
                    and 流协议工具._精确键(报文,['type','streamId','error'])
                    and 流协议工具._合法标识(报文.get('streamId'))
                    and type(错误) is dict
                    and 流协议工具._精确键(错误,['code','message','details'])
                    and isinstance(错误.get('code'),str)
                    and isinstance(错误.get('message'),str)
                    and type(错误.get('details')) is dict):
                return 报文
            raise 协议消息错误('网关：Remote 流服务端消息非法')
        return 流协议工具._解析报文(文本,校验)
