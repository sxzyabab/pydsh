'回合尾节点。回合本地动作和功能尾，助手放在哪不影响这里'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_渲染器 import 页面节点工具
lazy from ...约定.助手内容 import 助手内容
lazy from ..行与项.回合助手 import 回合助手文本
lazy from ..卡片.回合用量面板 import 回合用量面板
lazy from ..卡片.消息图标动作 import 消息图标动作
lazy from .渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_回合尾节点视图 import 样式模块,所有样式

__all__=['回合尾节点视图','所有样式']


@数据类(frozen=True)
class 回合尾规格:
    '''一条回合尾的只读形状。
    node 缺席或不在回合、步骤位置上时 可显示 为 False；
    data 缺席按空表；closing 缺席表示回合还没收束；
    性能用量 缺席按简洁档；访问 缺席时不允许分叉；
    聊天目标 缺席时既不能分叉也不判断最后一块是不是回复。
    '''
    可显示:bool=False
    回合位:object=None
    数据:object=None
    详细:bool=False
    允许分叉:bool=False
    更晚:bool=False
    以回复结束:bool=False
    收束:object=None
    消息号:object=None
    用量:object=None
    翻译:object=None
    在序号处分叉:object=None


class 回合尾末内容:
    '回合尾的末内容查找'
    @staticmethod
    def 末内容(快照:object,回合:object,跳过警告:bool)->dict|None:
        '从后往前找这条回合里最后一块真正的内容'
        #位置表认 dict 上的 getTurn，也认属性上的同名方法
        if type(快照) is not dict:
            return None
        位置=快照.get('locations')
        键表=[]
        if type(位置) is dict:
            取=位置.get('getTurn')
            if callable(取):
                键表=取(回合) or []
        elif 位置 is not None:
            try:
                取=位置.getTurn
            except AttributeError:
                取=None
            if callable(取):
                键表=取(回合) or []
        节点表=快照.get('nodes')
        #从后往前跳过回合尾和过程；跳过警告时再略过满令牌
        下标=len(键表)-1
        while 下标>=0:
            键=键表[下标]
            节点=None
            if type(节点表) is dict and 键 in 节点表:
                节点=节点表[键]
            elif 节点表 is not None and type(节点表) is not dict:
                try:
                    节点=节点表[键]
                except (KeyError,TypeError,AttributeError):
                    节点=None
            if type(节点) is dict:
                种=节点.get('kind')
                if 种 not in ('turn-tail','turn-process'):
                    if not (跳过警告 and 种=='turn-max-tokens'):
                        return 节点
            下标-=1
        return None


class 回合尾规格读取:
    '回合尾份额的归一'
    @staticmethod
    def 读回合尾规格(属性:dict)->回合尾规格:
        '份额只在这里读一次，渲染只读字段'
        #位置不在回合或步骤上则整条不显示
        节点=属性.get('node')
        if type(节点) is not dict:
            节点={}
        位置=节点.get('location')
        if type(位置) is not dict:
            位置={}
        回合位=None
        if 'kind' in 位置 and 位置['kind'] in ('turn','step'):
            候选=位置.get('turn')
            if type(候选) is dict:
                回合位=候选
        数据=节点.get('data')
        if type(数据) is not dict:
            数据={}
        收束=数据.get('closing')
        if type(收束) is not dict:
            收束=None

        #用量档、分叉权限和聊天快照各读一次
        用量源=属性.get('性能用量')
        详细=False
        if 用量源 is not None:
            详细=用量源.读快照()=='detailed'
        访问=属性.get('访问')
        允许分叉=False
        if callable(访问):
            允许分叉=bool(访问('session/fork'))
        聊天=属性.get('聊天目标')
        更晚=False
        以回复结束=False
        if 聊天 is not None:
            def 选更晚(快照:object)->bool:
                '后面还有聊天节点就不能从这里分叉'
                终=None
                if 收束 is not None and 'finalNode' in 收束:
                    候选=收束['finalNode']
                    if type(候选) is dict:
                        终=候选
                锚=回合尾末内容.末内容(快照,数据.get('turn'),True)
                锚序=锚['anchorSeq'] if type(锚) is dict and 'anchorSeq' in 锚 \
                    else -1
                if 锚序 is None:
                    锚序=-1
                if 终 is not None and 'seq' in 终 and 终['seq'] is not None:
                    终序=终['seq']
                elif 'seq' in 数据 and 数据['seq'] is not None:
                    终序=数据['seq']
                else:
                    终序=-1
                return 锚序>终序

            def 选回复(快照:object)->bool:
                '最后一回合的最后一块是面对用户的回复'
                #时间线最后一回合对上，才看最后一块是不是助手步骤
                if type(快照) is not dict:
                    return False
                时间线=快照.get('timeline')
                if type(时间线) is not dict:
                    return False
                序=时间线.get('turnOrder')
                if type(序) is not list or len(序)==0:
                    return False
                if 'turn' not in 数据 or 序[-1]!=数据['turn']:
                    return False
                最后=回合尾末内容.末内容(快照,数据['turn'],False)
                if type(最后) is not dict:
                    return False
                if 'kind' not in 最后 or 最后['kind']!='assistant-step':
                    return False
                步数据=最后.get('data')
                if type(步数据) is not dict:
                    return False
                块表=步数据.get('blocks')
                if type(块表) is not list:
                    return False
                块=None
                #从后往前跳过空的文本和推理，再问这块算不算回复
                下标=len(块表)-1
                while 下标>=0:
                    候选=块表[下标]
                    if type(候选) is dict:
                        种=候选.get('kind')
                        文=候选.get('text')
                        文=文 if type(文) is str else ''
                        if 种 not in ('text','reasoning') or 文.strip()!='':
                            块=候选
                            break
                    下标-=1
                return 块 is not None and 助手内容.有回复([块])

            聊天快照=聊天.取快照()
            更晚=bool(选更晚(聊天快照))
            以回复结束=bool(选回复(聊天快照))

        #收束末节点给出消息号；分叉回调不可调用就留空
        消息号=None
        if 收束 is not None and 'finalNode' in 收束:
            终=收束['finalNode']
            if type(终) is dict and 'messageId' in 终:
                消息号=终['messageId']
        用量=数据.get('tokenUsage')
        if type(用量) is not dict:
            用量=None
        切=属性.get('forkAt')
        return 回合尾规格(
            可显示=回合位 is not None,
            回合位=回合位,
            数据=数据,
            详细=详细,
            允许分叉=允许分叉,
            更晚=更晚,
            以回复结束=以回复结束,
            收束=收束,
            消息号=消息号,
            用量=用量,
            翻译=属性.get('t'),
            在序号处分叉=切 if callable(切) else None,
        )


class 回合尾节点视图(组件):
    '回合本地动作和功能尾。助手放在哪不影响这里'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#收束、用量与分叉判断都从快照来

    def 子组件(自身)->tuple:
        '详细档的用量面板与动作行。用量面板先声明，动作行的渲染经 取用量坑 把它放进结束位'
        规格=回合尾规格读取.读回合尾规格(自身.属性)
        if not 规格.可显示 or 规格.收束 is None:
            return ()
        声明=[]
        if 规格.详细 and 规格.用量 is not None:
            声明.append(('用量',回合用量面板,{
                'usage':规格.用量,
                't':规格.翻译,
            }))
        声明.append(('动作',消息图标动作,自身.动作份额(规格)))
        return tuple(声明)

    def 取用量坑(自身)->object:
        '动作行渲染时来取用量面板那一格。坑跨轮不变，取到的就是同一颗节点'
        return 自身.取坑('用量')

    def 动作份额(自身,规格:回合尾规格)->dict:
        '动作行的一份份额。分叉、额外动作与用量位都读活份额'
        收束=规格.收束
        槽=自身.属性.get('renderSlot')
        额外=[]
        if 规格.消息号 is not None and callable(槽):
            额外.extend(页面节点工具.收集节点(槽('conversation.chat.assistant-actions',{
                'messageId':规格.消息号,
            })))
        return {
            'text':回合助手文本.助手文本(
                收束['blocks'] if 收束 is not None and 'blocks' in 收束
                else None),
            'time':收束['time'] if 收束 is not None and 'time' in 收束
            else None,
            'clock':'end',
            'onBranch':自身.去分叉 if 规格.允许分叉 else None,
            'branchUnavailable':(
                规格.数据.get('branchUnavailable',False)
                or 规格.更晚),
            'class':'actions',
            'extraActions':额外,
            'usageAction':自身.取用量坑,
            't':规格.翻译,
        }

    def 渲染(自身)->object:
        '功能尾在前，动作行在后。没有可显示的尾就是空壳'
        规格=回合尾规格读取.读回合尾规格(自身.属性)
        属性={'class':'root','data-dsh-css':样式模块}
        if not 规格.可显示:
            return div(属性)
        属性['data-turn-tail']=str(
            规格.数据['turn']) if 'turn' in 规格.数据 else 'None'
        if 规格.收束 is not None:
            属性['data-actions-reveal']='always' if 规格.以回复结束 \
                else 'hover'
        子=[]
        槽=自身.属性.get('renderSlot')
        if callable(槽):
            属主={
                'turn':规格.回合位,
                'seq':规格.数据.get('seq'),
                'openFile':自身.属性.get('openFile'),
            }
            if 规格.收束 is not None:
                终=规格.收束.get('finalNode')
                if type(终) is dict and 'seq' in 终 and 终['seq'] is not None:
                    属主['seq']=终['seq']
            子.extend(页面节点工具.收集节点(槽('conversation.chat.turnTail',属主)))
        动作坑=自身.取坑('动作')
        if 动作坑 != None:
            子.append(动作坑)
        return div(属性,*子)

    def 去分叉(自身):
        '用尾节点自己的序号切开'
        规格=回合尾规格读取.读回合尾规格(自身.属性)
        if 规格.在序号处分叉 is None:
            return
        序号=规格.数据.get('seq')
        规格.在序号处分叉(序号)
