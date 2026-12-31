'增量的块到消息组装器'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ..契约.标识构造 import 标识构造工具
lazy from ..契约.类型 import 结束原因,达到令牌上限,正常停止
lazy from ....基础设施.通用工具 import 重载运算符
lazy from ..异常 import 永不错误#封闭联合穷尽失败
lazy from ..契约.消息 import 消息工具

__all__=('块组装器','组装结果')#仅中文公开名

@数据类(frozen=True)
class 组装结果:
    '一次组装留下的内容块，以及与这些块对齐的回放信封'
    内容块:tuple
    回放:object

class 块组装器:
    '把原始流块增量组装成完整内容块与最终助手消息'
    def __init__(自身):
        '初始化空的组装状态'
        自身.部分表={}
        自身.顺序=[]
        自身._用量=None
        自身._结束=None
        自身._回放状态=None

    @重载运算符('<<')
    def 推入(自身,块:dict):
        '把一块喂进组装状态'
        #未关闭的部分才吃增量；block-end 写入后不再改
        match 块['type']:
            case 'block-start':
                下标=块['index']
                if 下标 not in 自身.部分表:
                    自身.顺序.append(下标)
                    自身.部分表[下标]={
                        'blockType':块['blockType'],
                        'text':[],
                        'toolCallArguments':[],
                    }
            case 'text-delta' | 'reasoning-delta':
                块类型='text' if 块['type']=='text-delta' else 'reasoning'
                部分=自身.确保(块['index'],块类型)
                if 'block' not in 部分:
                    部分['text'].append(块['text'])
            case 'tool-call-delta':
                部分=自身.确保(块['index'],'tool-call')
                if 'block' not in 部分:
                    部分['toolCallId']=块['id']
                    if 'name' in 块 and len(块['name'])>0:
                        部分['toolCallName']=块['name']
                    部分['toolCallArguments'].append(块['argumentsDelta'])
            case 'block-end':
                部分=自身.确保(块['index'],块['block']['type'])
                if 'block' not in 部分:#权威块冻结该部分
                    部分['block']=块['block']
            case 'usage':
                自身._用量=块['usage']
            case 'finish':
                自身._结束=结束原因.从原始(块['reason'])
                自身._回放状态=块['replayState'] if 'replayState' in 块 else None
            case _:
                raise ValueError('助手流块类型不认识：'+repr(块))

    def 确保(自身,下标:object,块类型:str)->dict:
        '取出或创建部分块'
        部分=自身.部分表[下标] if 下标 in 自身.部分表 else None
        if 部分 is None:
            部分={'blockType':块类型,'text':[],'toolCallArguments':[]}
            自身.部分表[下标]=部分
            自身.顺序.append(下标)
        return 部分

    def 组装一块(自身,部分:dict,下标:object)->dict:
        '把部分块组装成内容块'
        if 'block' in 部分:
            return 部分['block']
        块类型=部分['blockType']
        if 块类型=='text':
            return {'type':'text','text':''.join(部分['text'])}
        if 块类型=='reasoning':
            return {'type':'reasoning','text':''.join(部分['text'])}
        if 块类型=='tool-call':
            调用=部分['toolCallId'] if 'toolCallId' in 部分 else None
            if 调用 is None:
                调用=标识构造工具.调用标识('call-'+str(下标))#缺 id 则按线下标合成
            名字=部分['toolCallName'] if 'toolCallName' in 部分 else None
            if 名字 is None:
                名字=''
            return {'type':'tool-call','id':调用,'name':名字,'arguments':''.join(部分['toolCallArguments'])}
        raise 永不错误('无法组装未完成的块，类型为 "'+块类型+'"')

    def 必须获取(自身,下标:object)->dict:
        '按下标获取部分块；order 有而下表无则违约'
        部分=自身.部分表[下标] if 下标 in 自身.部分表 else None
        if 部分 is None:
            raise 永不错误('块组装不变量被破坏：下标 '+str(下标)+' 没有部分块')
        return 部分

    def 已组装(自身)->组装结果:
        '达到令牌上限时丢掉不能安全执行的工具调用；回放元数据与发出块同源'
        全部=[]
        for 下标 in 自身.顺序:
            全部.append(自身.组装一块(自身.必须获取(下标),下标))
        结束=自身.结束
        #max-tokens 时标出要留的块，工具调用不留
        if isinstance(结束,达到令牌上限):
            保留标记=[]
            for 块 in 全部:
                保留标记.append(块['type']!='tool-call')
            块列表=[]
            位置=0
            while 位置<len(全部):
                if 保留标记[位置]:
                    块列表.append(全部[位置])
                位置+=1
        else:
            保留标记=None
            块列表=全部
        信封=自身._回放状态
        if 信封 is None or 'blocks' not in 信封 or 信封['blocks'] is None:
            return 组装结果(tuple(块列表),信封)
        #回放块数和发出块不一致就不用这份信封
        if len(信封['blocks'])!=len(全部):
            return 组装结果(tuple(块列表),None)
        if 保留标记 is None or len(块列表)==len(全部):
            return 组装结果(tuple(块列表),信封)
        #截断之后按同一标记剪回放块
        回放块=[]
        位置=0
        while 位置<len(信封['blocks']):
            if 保留标记[位置]:
                回放块.append(信封['blocks'][位置])
            位置+=1
        return 组装结果(tuple(块列表),{'response':信封['response'],'blocks':回放块})

    def 块列表(自身)->list:
        '按流顺序组装迄今见到的所有块'
        return list(自身.已组装().内容块)

    def 中断块列表(自身)->list:
        '组装中断流可安全定稿的前缀：非空白文本/推理；省略工具调用与未关闭未知块'
        留下=[]
        for 下标 in 自身.顺序:
            部分=自身.必须获取(下标)
            if 'block' in 部分:
                类型=部分['block']['type']
            else:
                类型=部分['blockType']
            if 类型!='text' and 类型!='reasoning':
                continue
            块=自身.组装一块(部分,下标)
            if (块['type']=='text' or 块['type']=='reasoning') and 块['text'].strip()!='':
                留下.append(块)
        return 留下

    @property
    def 用量(自身)->dict|None:
        '来自 usage 块的用量；尚未到达则为 None'
        return 自身._用量

    @property
    def 结束(自身)->结束原因:
        '来自 finish 块的结束原因；流结束时没有则为 stop'
        if 自身._结束 is None:
            return 正常停止()
        return 自身._结束

    @property
    def 回放状态(自身)->object:
        '终止 finish 块上的适配器私有回放状态；按块条目与发出块同步剪枝'
        return 自身.已组装().回放

    def 消息(自身,来源:dict)->dict:
        '已组装的助手消息。来源为不含 kind 的提供方/模型归属'
        return 消息工具.创建助手消息({'content':自身.块列表(),'source':来源})
