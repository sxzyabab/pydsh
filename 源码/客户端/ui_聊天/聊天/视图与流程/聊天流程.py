'聊天流程。按条目画节点席和组席，后面接本地回显和运行状态'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ....ui_基础界面组件 import 组件

lazy from .渲染条目 import 渲染条目读取,呈现变了,聊天变了,会话变了,投影变了
lazy from .聊天视图规格 import 聊天视图字段读取
lazy from ..行与项.消息项 import 待插话泡,待提交泡
lazy from ..卡片.聊天组席组件 import 聊天组席
lazy from ..卡片.聊天节点席 import 聊天节点席
lazy from .运行状态 import 运行状态

__all__=['聊天流程']


@数据类(frozen=True)
class 聊天流程规格:
    '''聊天流程的只读形状。
    entries 缺席或不是列表、元组时为空；
    pendingInputs 缺席或不是列表、元组时为空；
    聊天目标 缺席时既没有节点存储也没有导航锚；
    会话 缺席时按不在跑处理；
    lastInputTurn 缺席时不把待提交插进转录。
    '''
    原始条目:tuple=()
    待定:tuple=()
    节点存储:object=None
    在跑:bool=False
    起始:object=None
    末输入回合:object=None
    推迟折叠:bool=False
    工作目录:object=None
    分组存储:object=None
    呈现:object=None
    存储:object=None
    渲染槽:object=None
    工厂槽:object=None
    聊天目标:object=None
    载图:object=None
    打开文件:object=None
    检查调用:object=None
    分叉:object=None
    文件提及:object=None


class 聊天流程规格读取:
    '聊天流程份额的归一'
    @staticmethod
    def 读聊天流程规格(属性:dict)->聊天流程规格:
        '份额只在这里读一次，渲染只读字段'
        #先收条目和待定，再从聊天目标拿节点存储和最新锚
        原条目=属性.get('entries')
        条目=tuple(原条目) if type(原条目) in (list,tuple) else ()
        原待定=属性.get('pendingInputs')
        待定=tuple(原待定) if type(原待定) in (list,tuple) else ()
        聊天目标=属性.get('聊天目标')
        节点存储=None
        最新锚=None
        if 聊天目标 is not None:
            def 选节点(快照:object)->object:
                '节点存储'
                return 聊天视图字段读取.取字段(聊天视图字段读取.记录对象(快照),'nodes')

            def 选锚(快照:object)->object:
                '导航最后一项的锚'
                导航=聊天视图字段读取.取字段(聊天视图字段读取.记录对象(快照),'navigation')
                if 导航 is None:
                    return None
                try:
                    项=list(导航.items())
                except (AttributeError,TypeError):
                    return None
                if len(项)==0:
                    return None
                末=项[-1]
                if type(末) is tuple and len(末)>=2:
                    return 聊天视图字段读取.取字段(末[1],'anchorKey')
                return 聊天视图字段读取.取字段(末,'anchorKey')

            快照=聊天目标.取快照()
            节点存储=选节点(快照)
            最新锚=选锚(快照)

        #会话只取是否在跑；分组存储来自对话绑定的 chat 分组
        会话源=属性.get('会话')
        在跑=False
        if 会话源 is not None:
            会话=会话源.读快照()
            在跑=bool(聊天视图字段读取.取字段(聊天视图字段读取.记录对象(会话),'running'))
        分组存储=None
        对话绑定=属性.get('对话绑定')
        if 对话绑定 is not None:
            对话快照=对话绑定.读快照()
            视图=None if 对话快照 == None else 对话快照.视图面
            if 视图 is not None and hasattr(视图,'grouped'):
                分组存储=视图.grouped('chat')

        #最新锚落在未收束回合上时，用它的起点当运行计时
        起始=None
        if 节点存储 is not None and 最新锚 is not None:
            锚节点=节点存储.get(最新锚)
            if type(锚节点) is dict:
                位置=聊天视图字段读取.记录对象(聊天视图字段读取.取字段(锚节点,'location'))
                种=聊天视图字段读取.取字段(位置,'kind')
                if 种 in ('turn','step'):
                    回合=聊天视图字段读取.记录对象(聊天视图字段读取.取字段(位置,'turn'))
                    if 聊天视图字段读取.取字段(回合,'status')=='open':
                        起点=聊天视图字段读取.记录对象(聊天视图字段读取.取字段(回合,'start'))
                        起始=聊天视图字段读取.取字段(起点,'time')
        末输入回合=属性.get('lastInputTurn')
        return 聊天流程规格(
            原始条目=条目,
            待定=待定,
            节点存储=节点存储,
            在跑=在跑,
            起始=起始,
            末输入回合=末输入回合,
            推迟折叠=bool(属性.get('deferCollapse')),
            工作目录=属性.get('cwd'),
            分组存储=分组存储,
            呈现=属性.get('呈现'),
            存储=属性.get('存储'),
            渲染槽=属性.get('renderSlot'),
            工厂槽=属性.get('renderFactorySlot'),
            聊天目标=聊天目标,
            载图=属性.get('loadImage'),
            打开文件=属性.get('openFile'),
            检查调用=属性.get('inspectCall'),
            分叉=属性.get('forkAt'),
            文件提及=属性.get('fileMentions'),
        )


class 聊天流程(组件):
    '节点和组共用一份席位表，渲染器按标识复用实例'
    __样式表__=()
    必需份额=('呈现','renderSlot','renderFactorySlot')
    __监听事件__=(呈现变了,聊天变了,会话变了,投影变了)#节点与分组都从这几份快照现读

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，行序留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.行号=()

    def 席属性(自身,规格:聊天流程规格)->dict:
        '节点席与组席共用的份额。两个子类自己声明需要的窄门面'
        return {
            'nodeStore':规格.节点存储,
            'groupStore':规格.分组存储,
            '呈现':规格.呈现,
            '存储':规格.存储,
            'renderSlot':规格.渲染槽,
            'renderFactorySlot':规格.工厂槽,
            'deferCollapse':规格.推迟折叠,
            'cwd':规格.工作目录,
            'openFile':规格.打开文件,
            'inspectCall':规格.检查调用,
            'forkAt':规格.分叉,
            'loadImage':规格.载图,
            'fileMentions':规格.文件提及,
            '聊天目标':规格.聊天目标,
        }

    def 泡属性(自身,规格:聊天流程规格,待定:object)->tuple:
        '一条待定输入的份额与类'
        基={
            'loadImage':规格.载图,
            'renderFactorySlot':规格.工厂槽,
        }
        if type(待定) is dict and 'requestId' in 待定:
            基['submission']=待定
            return 待提交泡,基
        内容=聊天视图字段读取.取字段(待定,'content') if type(待定) is dict else None
        基['content']=内容
        return 待插话泡,基

    def 尾节点(自身,规格:聊天流程规格,末:object)->object:
        '最后一条条目对应的节点'
        节点存储=规格.节点存储
        if type(末) is not dict or 'kind' not in 末 or 末['kind']!='node':
            return None
        键=聊天视图字段读取.取字段(末,'key')
        if 节点存储 is None or 键 is None:
            return None
        return 节点存储.get(键)

    def 排席(自身,规格:聊天流程规格)->tuple:
        '按条目、回显和运行状态算出这一轮的行序与声明'
        #待定里带 requestId 的走提交泡，其余走插话泡
        席基=自身.席属性(规格)
        待定行=[]
        声明=[]
        for 序号,待定 in enumerate(规格.待定):
            类,属性=自身.泡属性(规格,待定)
            键='泡'+str(序号)
            待定行.append(键)
            声明.append((键,类,属性))

        #节点和组按渲染键各占一席，不认识的种类直接抛
        条目键=[]
        for 原 in 规格.原始条目:
            渲染=渲染条目读取.读渲染条目(原)
            键=渲染条目读取.聊天渲染键(原)
            条目键.append(键)
            if 渲染.种类=='node':
                属性=dict(席基)
                属性['nodeKey']=渲染.条目键
                if 渲染.组内部分 is not None:
                    属性['groupPart']=渲染.组内部分
                声明.append((键,聊天节点席,属性))
            elif 渲染.种类=='group':
                属性=dict(席基)
                属性['groupKey']=渲染.条目键
                声明.append((键,聊天组席,属性))
            else:
                raise ValueError('聊天渲染条目类型不认识：'+repr(原))

        #尾是打开中的回合过程、且不是末次输入回合时，把转录排位的待定插到最后一条之前
        末=规格.原始条目[-1] if len(规格.原始条目)>0 else None
        尾=自身.尾节点(规格,末)
        插话位置=None
        if type(尾) is dict and 聊天视图字段读取.取字段(尾,'kind')=='turn-process':
            位置=聊天视图字段读取.记录对象(聊天视图字段读取.取字段(尾,'location'))
            回合=聊天视图字段读取.记录对象(聊天视图字段读取.取字段(位置,'turn'))
            if 聊天视图字段读取.取字段(位置,'kind')=='turn' \
                    and 聊天视图字段读取.取字段(回合,'status')=='open' \
                    and 聊天视图字段读取.取字段(回合,'turn')!=规格.末输入回合:
                下标=0
                for 待定 in 规格.待定:
                    if type(待定) is dict and 'requestId' in 待定 \
                            and 聊天视图字段读取.取字段(待定,'placement')=='transcript':
                        if 下标<len(待定行):
                            插话位置=下标
                        break
                    下标+=1

        #选中的那条插到最后一条之前，其余待定跟在条目后；在跑时再挂运行状态
        插入=插话位置 is not None and len(条目键)>0
        行号=[]
        for 序号,键 in enumerate(条目键):
            if 插入 and 序号==len(条目键)-1:
                行号.append(待定行[插话位置])
            行号.append(键)
        if not 插入:
            行号.extend(待定行)
        else:
            for 序号,键 in enumerate(待定行):
                if 序号!=插话位置:
                    行号.append(键)
        if 规格.在跑:
            行号.append('状态')
            声明.append(('状态',运行状态,{'startTime':规格.起始}))
        return 行号,tuple(声明)

    def 子组件(自身)->tuple:
        '这一轮要画的行，按行序声明'
        规格=聊天流程规格读取.读聊天流程规格(自身.属性)
        行号,声明=自身.排席(规格)
        自身.行号=行号
        return 声明

    def 渲染(自身)->object:
        '按行序交出各行的坑。流程宿主不占布局，子节点直接参与父布局'
        坑列=[]
        for 键 in 自身.行号:
            坑=自身.取坑(键)
            if 坑 != None:
                坑列.append(坑)
        return div({'data-chat-flow-host':''},*坑列)
