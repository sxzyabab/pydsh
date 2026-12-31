'持久的 pi-ai 回放元数据与助手历史重建'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy from json import JSONDecodeError
lazy from ..llm import 语言模型错误,回放状态非法

__all__=('回放工具',)#仅中文公开名

结束原因集合=('stop','length','toolUse','error','aborted')
块类型集合=('text','reasoning','tool-call')
签名字段=('textSignature','thinkingSignature','thoughtSignature')
必填字符串=('api','provider','model')

class 回放工具:
    '派爱回放信封的投影、校验与助手历史重建。信封是落盘记录，保持线上键名'
    @staticmethod
    def 解析参数(原始:str)->dict:
        '解析工具调用参数 JSON；畸形则容忍为 {}'
        try:
            已解析=json.loads(原始)
            if isinstance(已解析,dict):
                return 已解析
        except JSONDecodeError:#只吞畸形 JSON；数组、原语与抛出都落到下方空对象
            pass
        return {}

    @staticmethod
    def 空派用量()->dict:
        '构造历史派爱消息所需的零用量'
        return {
            'input':0,
            'output':0,
            'cacheRead':0,
            'cacheWrite':0,
            'totalTokens':0,
            'cost':{'input':0,'output':0,'cacheRead':0,'cacheWrite':0,'total':0},
        }

    @classmethod
    def 转派回放状态(类,消息:object,请求模型:str|None=None)->dict:
        '把一次成功的派爱响应投影成最小持久回放信封。消息为 SDK 对象'
        if 请求模型 is None:
            请求模型=消息.model
        原生模型=消息.model
        响应模型=消息.responseModel
        if 消息.api=='anthropic-messages' and 原生模型!=请求模型:#Anthropic 别名/回落记入 responseModel
            响应模型=原生模型
        块列表=[]
        #只留块级签名和脱敏，正文不进信封
        for 派爱块 in 消息.content:
            类型=派爱块.type
            if 类型=='text':
                投影={'type':'text'}
                签名=派爱块.textSignature
                if 签名 is not None:
                    投影['textSignature']=签名
                块列表.append(投影)
            elif 类型=='thinking':
                投影={'type':'reasoning'}
                签名=派爱块.thinkingSignature
                if 签名 is not None:
                    投影['thinkingSignature']=签名
                脱敏=派爱块.redacted
                if 脱敏 is not None:
                    投影['redacted']=脱敏
                块列表.append(投影)
            elif 类型=='toolCall':
                投影={'type':'tool-call'}
                签名=派爱块.thoughtSignature
                if 签名 is not None:
                    投影['thoughtSignature']=签名
                块列表.append(投影)
        响应={
            'kind':'pi-ai',
            'version':2,
            'api':消息.api,
            'provider':消息.provider,
            'model':请求模型,
            'stopReason':消息.stopReason,
        }
        if 响应模型 is not None:
            响应['responseModel']=响应模型
        响应标识=消息.responseId
        if 响应标识 is not None:
            响应['responseId']=响应标识
        力度=getattr(消息,'providerThinkingLevel',None)
        if 力度 is not None:
            响应['providerThinkingLevel']=力度
        return {'response':响应,'blocks':块列表}

    @staticmethod
    def 非法回放(消息:str):
        '非法回放状态'
        raise 回放状态非法(f'派爱回放状态不合法：{消息}')

    @classmethod
    def 读取回放状态(类,原始值:object)->dict:
        '在适配器私有状态到达 pi-ai 之前校验它'
        #根和响应半边先挡住，种类与版本不对就停
        if not isinstance(原始值,dict):
            return 类.非法回放('必须是回放信封')
        原始响应=原始值.get('response')
        if not isinstance(原始响应,dict):
            return 类.非法回放('响应必须是对象')
        if 原始响应.get('kind')!='pi-ai':
            return 类.非法回放('未知的回放种类')
        if 原始响应.get('version')!=2:
            return 类.非法回放(f'不支持的回放版本 {原始响应["version"] if "version" in 原始响应 else None}')
        for 字段名 in 必填字符串:
            字段=原始响应.get(字段名)
            if not isinstance(字段,str) or len(字段)==0:
                return 类.非法回放(f'{字段名} 必须是非空字符串')
        if str(原始响应.get('stopReason')) not in 结束原因集合:
            return 类.非法回放('未知的结束原因')
        #可选字段可以缺席，出现了就必须是声明的类型
        if 原始响应.get('responseModel') is not None and not isinstance(原始响应.get('responseModel'),str):
            return 类.非法回放('responseModel 必须是字符串')
        if 原始响应.get('responseId') is not None and not isinstance(原始响应.get('responseId'),str):
            return 类.非法回放('responseId 必须是字符串')
        if 原始响应.get('providerThinkingLevel') is not None and not isinstance(原始响应.get('providerThinkingLevel'),str):
            return 类.非法回放('providerThinkingLevel 必须是字符串')
        if not isinstance(原始值.get('blocks'),list):
            return 类.非法回放('blocks 必须是数组')
        下标=0
        #按出现顺序核类型、签名和脱敏旗标
        for 块值 in 原始值['blocks']:
            if not isinstance(块值,dict):
                return 类.非法回放(f'第 {下标} 块必须是对象')
            if str(块值.get('type')) not in 块类型集合:
                return 类.非法回放(f'第 {下标} 块的类型未知')
            for 签名 in 签名字段:
                if 块值.get(签名) is not None and not isinstance(块值.get(签名),str):
                    return 类.非法回放(f'第 {下标} 块的 {签名} 必须是字符串')
            if 块值.get('redacted') is not None and not isinstance(块值.get('redacted'),bool):
                return 类.非法回放(f'第 {下标} 块的 redacted 必须是布尔')
            下标+=1
        return {'response':原始响应,'blocks':原始值['blocks']}

    @classmethod
    def 外来助手(类,消息:dict)->dict:
        '转换提供方中立块，不把它们当作同模型回放'
        来源=消息['source']
        来源种类=来源['kind']
        #只有 kind 为 model 才保留提供方和模型，其它来源当外来
        模型来源=来源 if 来源种类=='model' else None
        内容=[]
        #不读回放元数据，签名和脱敏都不抄
        for 内容块 in 消息['content']:
            类型=内容块['type']
            if 类型=='text':
                内容.append({'type':'text','text':内容块['text']})
            elif 类型=='reasoning':
                内容.append({'type':'thinking','thinking':内容块['text']})
            elif 类型=='tool-call':
                内容.append({
                    'type':'toolCall',
                    'id':内容块['id'],
                    'name':内容块['name'],
                    'arguments':类.解析参数(内容块['arguments']),
                })
            elif 类型=='image':
                raise 语言模型错误('派爱历史无法表示助手消息里的图片','UNSUPPORTED_CONTENT')
        #结束原因看有没有工具调用，不读回放里的 stopReason
        有工具=False
        for 内容片 in 内容:
            if 内容片['type']=='toolCall':
                有工具=True
                break
        #没有模型来源时钉成外来，避免撞上已配置路由
        提供方='dsh-foreign'
        模型='dsh-foreign'
        if 模型来源 is not None:
            提供方=模型来源['provider']
            模型=模型来源['model']
        return {
            'role':'assistant',
            'content':内容,
            'api':'dsh-foreign',
            'provider':提供方,
            'model':模型,
            'usage':类.空派用量(),
            'stopReason':'toolUse' if 有工具 else 'stop',
            'timestamp':0,
        }

    @classmethod
    def 回放助手(类,消息:dict,来源:dict,原始状态:object)->dict:
        '把持久 harness 内容与已校验的派爱回放元数据重新组合'
        #先校验；非法状态不得拼进派爱历史
        状态=类.读取回放状态(原始状态)
        响应=状态['response']
        if 响应['provider']!=来源['provider']:
            return 类.非法回放('回放提供方与助手来源不一致')
        if 响应['model']!=来源['model']:
            return 类.非法回放('回放模型与助手来源不一致')
        块列=消息['content']
        if len(状态['blocks'])!=len(块列):
            return 类.非法回放('回放块数与助手内容不一致')
        内容=[]
        下标=0
        #正文用 harness，签名和脱敏只从回放补
        for 内容块 in 块列:
            回放=状态['blocks'][下标]
            块类型=内容块['type']
            if 回放 is None or 回放['type']!=块类型:
                return 类.非法回放(f'第 {下标} 块与助手内容对不上')
            if 块类型=='text':
                重组={'type':'text','text':内容块['text']}
                if 回放.get('textSignature') is not None:
                    重组['textSignature']=回放['textSignature']
                内容.append(重组)
            elif 块类型=='reasoning':
                重组={'type':'thinking','thinking':内容块['text']}
                if 回放.get('thinkingSignature') is not None:
                    重组['thinkingSignature']=回放['thinkingSignature']
                if 回放.get('redacted') is not None:
                    重组['redacted']=回放['redacted']
                内容.append(重组)
            elif 块类型=='tool-call':
                重组={
                    'type':'toolCall',
                    'id':内容块['id'],
                    'name':内容块['name'],
                    'arguments':类.解析参数(内容块['arguments']),
                }
                if 回放.get('thoughtSignature') is not None:
                    重组['thoughtSignature']=回放['thoughtSignature']
                内容.append(重组)
            else:
                return 类.非法回放(f'第 {下标} 块的类型无法回放')
            下标+=1
        #Anthropic 把别名/回落写在 model，其余协议用请求身份
        if 响应['api']=='anthropic-messages':
            模型=响应['responseModel'] if 响应.get('responseModel') is not None else 响应['model']
        else:
            模型=响应['model']
        结果={
            'role':'assistant',
            'content':内容,
            'api':响应['api'],
            'provider':响应['provider'],
            'model':模型,
            'usage':类.空派用量(),
            'stopReason':响应['stopReason'],
            'timestamp':0,
        }
        if 响应.get('responseModel') is not None:
            结果['responseModel']=响应['responseModel']
        if 响应.get('responseId') is not None:
            结果['responseId']=响应['responseId']
        if 响应.get('providerThinkingLevel') is not None:
            结果['providerThinkingLevel']=响应['providerThinkingLevel']
        return 结果

    @classmethod
    def 转派助手(类,消息:dict,降级:可调用|None=None)->dict:
        '把一条持久 harness 助手消息转换成派爱历史。不可用的回放降级为提供方中立'
        来源=消息['source']
        种类=来源['kind']#只有 model 才可能带同模型回放状态
        回放=来源['replayState'] if 'replayState' in 来源 else None#缺席不加字段
        if 种类!='model' or 回放 is None:
            return 类.外来助手(消息)
        try:
            return 类.回放助手(消息,来源,回放)
        except 回放状态非法 as 错误:
            if 降级 is not None:
                降级(错误.message)
            return 类.外来助手(消息)
