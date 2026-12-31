'''子槽的展开：把已登记条目按规格安放成坑，以及会话范围组件。

子槽包裹与根包裹共用 出口.槽位包裹，这里只补「同一个盒跨父级刷新仍复用」
与「按 single / keyed / list / chain 逐个安放」两件事。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..ui_槽位 import 过期授权错误,槽位所有权错误#过期与所有权
lazy from .异常 import 槽组装错误#装配失败
lazy from .出口 import 槽位包裹#子槽包裹的基类
lazy from .页面节点 import 故障面,页面节点工具
lazy from .组件呈现 import 组件呈现工具#登记变坑
if 仅类型检查:
    from .渲染会话 import 渲染会话
    from .登记表 import 槽位只读面

__all__=[
    '列表行','登记条目工具','子槽座位工具','槽内容渲染工具','子槽包裹',
]


@数据类(frozen=True)
class 列表行:
    '列表槽里的一行。条目缺席表示这一格被遮蔽，要画干涸格'
    条目:object
    标识:object
    顺序:object

    @staticmethod
    def 顺序键(行:列表行)->object:
        '列表行按 order 排'
        return 行.顺序


class 登记条目工具:
    '登记表里一条条目的读取。options 是登记时交来的 dict，缺席或形态不对都按「没有这一项」'
    @staticmethod
    def 读选项(条目:object)->dict|None:
        '这一条登记留下的 options。缺席或形态不对都是 None'
        形=条目.get('options') if isinstance(条目,dict) else None
        return 形 if isinstance(形,dict) else None

    @staticmethod
    def 读选项键(条目:object)->object|None:
        '按键槽里这一条占哪一格'
        形=登记条目工具.读选项(条目)
        return None if 形 is None else 形.get('key')

    @staticmethod
    def 读选项标识(条目:object)->object|None:
        '列表槽里这一条的标识'
        形=登记条目工具.读选项(条目)
        return None if 形 is None else 形.get('id')

    @staticmethod
    def 读选项顺序(条目:object)->object:
        '列表槽里的显示序。缺了是 0'
        形=登记条目工具.读选项(条目)
        if 形 is None or 'order' not in 形:
            return 0
        return 形['order']


class 子槽座位工具:
    '一个主人的子槽声明收成座位：renderSlot、renderSlotChain 与 SessionProvider'
    @staticmethod
    def 读会话标识(引用:object)->object|None:
        '会话引用上的标识。对象式引用读属性，字典式引用读键'
        if isinstance(引用,dict):
            return 引用.get('sessionId')
        return getattr(引用,'sessionId',None)

    @staticmethod
    def 绑定子槽(会话:渲染会话,主人:object,是工厂:bool)->tuple:
        '返回这一主人的 renderSlot 与 renderSlotChain'
        def 活着()->bool:
            '主人是否还在台账上'
            return 会话.当前宿主.工厂仍存活(主人) if 是工厂 else 会话.当前宿主.条目仍存活(主人)

        def 渲染子(子键:object,拥有方:object,选项:object,链:bool)->object|None:
            '检查声明后交出 data-slot 包裹'
            if 活着() is False:#已经卸下
                接口名='renderSlotChain' if 链 else 'renderSlot'
                来源='一个已拆除的工厂' if 是工厂 else '一条已拆除的登记'
                raise 过期授权错误(接口名+'("'+str(子键)+'") 来自'+来源)
            子表=主人.get('children') if isinstance(主人,dict) else None
            声明=子表.get(子键) if isinstance(子表,dict) else None
            if 声明 is None:#没声明
                if 是工厂:
                    raise 槽位所有权错误('槽"'+str(子键)+'"没有被这个工厂声明')
                raise 槽位所有权错误('槽"'+str(子键)+'"没有被这个条目的 children 声明')
            种类=声明.get('kind') if isinstance(声明,dict) else None
            if 链 is False and 种类=='chain':#普通接口不能画链
                raise 槽位所有权错误('槽"'+str(子键)+'"声明为"chain" — 请用 renderSlotChain')
            if 链 and 种类!='chain':#链接口只能画链
                raise 槽位所有权错误(
                    '槽"'+str(子键)+'"声明为"'+str(种类)+'"，不是"chain" — 请用 renderSlot')
            内联=isinstance(声明,dict) and 声明.get('inline')
            份额=拥有方 if isinstance(拥有方,dict) else {}
            return 子槽座位工具.取子槽包裹(会话,主人,子键,份额,选项,内联).建()#同一主人同一键永远是同一个盒

        def 渲染槽(子键:object,拥有方:object,选项:object=None)->object|None:
            '普通子槽'
            return 渲染子(子键,拥有方,选项,False)

        def 渲染链(子键:object,拥有方:object,选项:object=None)->object|None:
            '链子槽'
            return 渲染子(子键,拥有方,选项,True)

        return 渲染槽,渲染链

    @staticmethod
    def 取子槽包裹(会话:渲染会话,主人:object,子键:str,份额:dict,选项:object,内联:object)->子槽包裹:
        '同一主人下的同一槽键取回同一个包裹。盒与坑表跟着包裹活，这一轮的份额换上去'
        主人身份=id(主人)#主人是条目或工厂定义，dict 不能当键，寿命由登记表管
        包裹=会话.读子槽包裹(主人身份,子键)
        if 包裹 is not None:
            包裹.拥有方=份额
            包裹.选项=选项
            包裹.声明内联=内联
            return 包裹
        包裹=子槽包裹(会话,子键,份额,选项,内联)
        包裹.键=(主人身份,子键)
        包裹.主人=主人#存住主人对象，id 不会被回收后复用给别的条目
        会话.记子槽包裹(主人身份,子键,包裹)
        return 包裹

    @staticmethod
    def 加子槽座位(会话:渲染会话,主人:object,是工厂:bool,座位:dict):
        '有子声明才放 renderSlot。含链或非根子槽时再加对应座位'
        子表=主人.get('children') if isinstance(主人,dict) else None
        if isinstance(子表,dict) is False:
            return
        渲染槽,渲染链=子槽座位工具.绑定子槽(会话,主人,是工厂)
        座位['renderSlot']=渲染槽
        有链=any(isinstance(规格,dict) and 规格.get('kind')=='chain' for 规格 in 子表.values())
        有会话=any(isinstance(规格,dict) and 规格.get('scope')!='root' for 规格 in 子表.values())
        if 有链:
            座位['renderSlotChain']=渲染链
        if 有会话:
            座位['SessionProvider']=子槽座位工具.造会话范围组件(会话)

    @staticmethod
    def 造会话范围组件(会话:渲染会话)->可调用:
        '''一个 SessionProvider。调用时把子树标成某一份会话。

        子树没有会话就把它的包裹拆掉；有会话就换成那份绑定再刷新。'''
        已有=会话.会话范围组件
        if 已有 is not None:
            return 已有

        def 范围组件(属性:object)->object|None:
            '按这一次的子节点换会话绑定。换了会话就把旧的包裹放掉'
            显式=isinstance(属性,dict) and 属性.get('session') is not None
            if 显式:
                标识=子槽座位工具.读会话标识(属性['session'])
                if 标识 is None:
                    raise 槽组装错误('SessionProvider 收到的 session 里没有会话标识')
            else:
                标识=会话.当前会话标识
            子=属性.get('children') if isinstance(属性,dict) else None
            包裹=会话.读节点包裹(子)
            with 会话.在会话下(标识):
                if 标识 is None:
                    空=属性.get('empty') if isinstance(属性,dict) else None
                    结果=空() if callable(空) else None
                else:
                    结果=子
                if 包裹 is not None:
                    if 结果 is 子:
                        包裹.刷新()
                    else:
                        包裹.拆除()
            return 结果
        会话.会话范围组件=范围组件
        return 范围组件


class 槽内容渲染工具:
    '一个槽这一轮的内容：合成份额安放条目，按 single、keyed、list、chain 分发'
    @staticmethod
    def 渲染条目(会话:渲染会话,包裹:槽位包裹,槽键:str,条目:object,作用域:object,会话标识:object,槽注入:object,拥有方:object,标识:object)->object|None:
        '合成份额并把组件安放进它的坑，交回坑'
        座位={}
        座位['renderFactorySlot']=会话.工厂槽(条目)
        子槽座位工具.加子槽座位(会话,条目,False,座位)
        注入=会话.读条目注入(条目,None if 作用域=='root' else 会话标识)
        槽属性=槽注入.get('props') if isinstance(槽注入,dict) else {}
        合并=dict(座位)
        合并.update(注入)
        合并.update(槽属性)
        合并.update(拥有方 if isinstance(拥有方,dict) else {})
        if '存储' not in 合并 and isinstance(条目,dict) and 条目.get('存储') is not None:
            合并['存储']=条目['存储']
        if 会话标识 is not None:
            合并['会话标识']=会话标识
        return 组件呈现工具.安放组件(包裹,(id(条目),标识),条目.get('component'),合并,槽键)

    @staticmethod
    def 渲染出口内容(会话:渲染会话,包裹:槽位包裹,槽键:str,拥有方:object,选项:object,标签:可调用)->object|None:
        '按 single、keyed、list、chain 把已登记子项安放出来'
        if 会话.已死:
            return None
        宿主=会话.当前宿主
        规格=宿主.读规格(槽键)
        if 规格 is None:
            return None
        种类=规格.get('kind') if isinstance(规格,dict) else None
        仅回退=isinstance(选项,dict) and 选项.get('fallbackOnly')
        if 种类=='chain' and 仅回退:
            return 槽内容渲染工具.渲染链结果(会话,槽键,None,选项,标签)
        作用域=规格.get('scope') if isinstance(规格,dict) else None
        会话标识=会话.当前会话标识
        if 作用域=='session' and 会话标识 is None:
            raise 槽组装错误('严格会话槽"'+str(槽键)+'"在没有会话标识的情况下被渲染')
        条目列表=宿主.读条目(槽键)
        槽注入=会话.读槽注入(规格.get('inject') if isinstance(规格,dict) else None)

        def 守卫(条目:object,拥有:object=None)->object|None:
            '把一条登记安放进坑。安放失败时它自己交回故障面'
            拥有方值=拥有方 if 拥有 is None else 拥有
            if 作用域=='session':
                标识值=会话.当前会话标识
                if 标识值 is None:
                    raise 槽组装错误(
                        '严格会话槽"'+str(槽键)+'"在没有会话标识的情况下被渲染')
                return 槽内容渲染工具.渲染条目(
                    会话,包裹,槽键,条目,'session',标识值,槽注入,拥有方值,0)
            if 作用域=='session-maybe':
                #可选会话的壳交出的是节点，没有实例，所以重挂与否按会话标识判断
                标识值=会话.当前会话标识
                return 槽内容渲染工具.渲染条目(会话,包裹,槽键,条目,'session-maybe',
                    标识值,槽注入,拥有方值,id(标识值) if 标识值 is not None else 0)
            return 槽内容渲染工具.渲染条目(
                会话,包裹,槽键,条目,'root',None,槽注入,拥有方值,0)

        def 干涸格()->object:
            '这一格的登记被遮蔽时留下的占位'
            节点=故障面.建(会话,标签,
                '这块界面暂时不可用','负责这里的插件已经停止，刷新页面后可能恢复。',
                str(槽键))
            节点.setAttribute('data-slot-error',str(槽键))
            return 节点

        if 种类=='single':
            胜出=宿主.读取胜出(槽键)
            条目=胜出[0] if len(胜出)>0 else None
            if 条目 is None:
                if len(条目列表)>0:
                    return 干涸格()
                return 选项.get('fallback') if isinstance(选项,dict) else None
            return 守卫(条目)
        if 种类=='keyed':
            条目键=选项.get('entryKey') if isinstance(选项,dict) else None
            条目=None
            for 项 in 宿主.读取胜出(槽键):
                if 登记条目工具.读选项键(项)==条目键:
                    条目=项
                    break
            if 条目 is None:
                占用=any(登记条目工具.读选项键(项)==条目键 for 项 in 条目列表)
                if 占用:
                    return 干涸格()
                return 选项.get('fallback') if isinstance(选项,dict) else None
            return 守卫(条目)
        if 种类=='chain':
            return 槽内容渲染工具.渲染链结果(
                会话,槽键,槽内容渲染工具.选链条目(会话,槽键,条目列表,拥有方,守卫),选项,标签)
        return 槽内容渲染工具.渲染列表格(宿主,槽键,条目列表,选项,守卫,干涸格)

    @staticmethod
    def 选链条目(会话:渲染会话,槽键:str,条目列表:tuple,拥有方:object,守卫:可调用)->object|None:
        '链槽按选择器选举。选择器崩溃当作谢绝，其余条目照常参与'
        当选=None
        for 条目 in 条目列表:
            try:
                选择=条目.get('select') if isinstance(条目,dict) else None
                命中=选择(拥有方) if callable(选择) else None
            except Exception as 错误:
                登记方=条目.get('registrant') if isinstance(条目,dict) else None
                会话.上下文.日志.警告(
                    'ui-renderer: 链选择器崩溃，视为谢绝 slot='+str(槽键)
                    +' registrant='+str(登记方 if 登记方 is not None else '未知登记方'),错误)
                continue
            if 命中 is not None:
                带命中=dict(拥有方) if isinstance(拥有方,dict) else {}
                带命中['matched']=命中
                当选=守卫(条目,带命中)
                break
        return 当选

    @staticmethod
    def 渲染链结果(会话:渲染会话,槽键:str,当选:object,选项:object,标签:可调用)->object|None:
        '没有覆盖层时返回当选或回退。有覆盖层时回退留在原位'
        回退=选项.get('fallback') if isinstance(选项,dict) else None
        if not (isinstance(选项,dict) and 选项.get('overlay')):#普通链
            return 当选 if 当选 is not None else 回退
        显隐=当选 is not None#有当选就藏起回退
        锚=页面节点工具.建占位盒(会话,标签,{'data-chain-overlay-fallback':str(槽键)},回退)
        if 显隐:
            页面节点工具.挂进(锚,当选)
        return 锚

    @staticmethod
    def 渲染列表格(宿主:槽位只读面,槽键:str,条目列表:tuple,选项:object,守卫:可调用,干涸格:可调用)->object|None:
        '列表槽：胜出的排在前面，被遮蔽的补成干涸格，按 order 排'
        行列表=[]
        行标识=set()
        for 条目 in 宿主.读取胜出(槽键):
            标识=登记条目工具.读选项标识(条目)
            行列表.append(列表行(条目,标识,登记条目工具.读选项顺序(条目)))
            行标识.add(标识)
        for 条目 in 条目列表:
            标识=登记条目工具.读选项标识(条目)
            if 标识 in 行标识:
                continue
            行标识.add(标识)
            行列表.append(列表行(None,标识,登记条目工具.读选项顺序(条目)))
        行列表.sort(key=列表行.顺序键)
        if isinstance(选项,dict) and 'only' in 选项:
            仅=选项['only']
            行列表=[行 for 行 in 行列表 if 行.标识==仅]
        if len(行列表)==0:
            return 选项.get('fallback') if isinstance(选项,dict) else None
        行元素=[]
        for 行 in 行列表:
            if 行.条目 is None:
                行元素.append(干涸格())
            else:
                行元素.append(守卫(行.条目))
        return 行元素


class 子槽包裹(槽位包裹):
    '子槽包裹。最外层不占布局，带 data-slot，已登记子项的坑在里面'
    def __init__(自身,会话:渲染会话,槽键:str,拥有方:object,选项:object,声明内联:object):
        '先不画。调用渲染才创建元素'
        super().__init__(会话)
        自身.槽键=槽键
        自身.拥有方=拥有方 if isinstance(拥有方,dict) else {}
        自身.选项=选项
        自身.声明内联=声明内联
        自身.标签=None#锚点标签，首次 建 时才有
        自身.已画=False#内容是否画过
        自身.键=None#在子槽包裹表里的键，拆除时按它摘表
        自身.主人=None#键里那个主人对象，存住它 id 才不会回收时复用

    def 建(自身)->object|None:
        '''交出这个子槽的盒。盒建一次，此后每次只把它交回去。

        父级刷新只是重新交回同一个盒，不刷新里面的条目。槽里的条目各自
        按 __监听事件__ 刷新自己，不靠父级带着走。登记变更由订阅单独触发。'''
        if 自身.会话.已死:
            return 自身.盒
        宿主=自身.会话.当前宿主
        if 自身.盒 != None:
            return 自身.盒
        自身.标签=页面节点工具.锚标签(宿主.读规格(自身.槽键),自身.声明内联)
        自身.认盒(页面节点工具.读文档(自身.会话),
            页面节点工具.建占位盒(自身.会话,自身.标签,{'data-slot':str(自身.槽键)}))
        自身.订变更(宿主,自身.槽键)
        规格=宿主.读规格(自身.槽键)
        作用域=规格.get('scope') if isinstance(规格,dict) else None
        仅回退=isinstance(自身.选项,dict) and 自身.选项.get('fallbackOnly')
        if 作用域=='session' and 自身.会话.当前会话标识 is None and not 仅回退:
            return 自身.盒#等 SessionProvider 换会话，那时由它调刷新
        自身.刷新()
        return 自身.盒

    def 画内容(自身):
        '按当前会话把这一轮该有的坑按顺序整批交给盒'
        自身.已画=True
        内容=槽内容渲染工具.渲染出口内容(
            自身.会话,自身,自身.槽键,自身.拥有方,自身.选项,自身.标签)
        自身.换成这一批(页面节点工具.收集节点(内容))

    def 拆除(自身):
        '先从子槽包裹表摘掉自己，再走基类的退订与清盒'
        if 自身.已拆:
            return
        if 自身.键 is not None:
            自身.会话.忘子槽包裹(自身.键[0],自身.键[1])
            自身.键=None
            自身.主人=None
        槽位包裹.拆除(自身)
