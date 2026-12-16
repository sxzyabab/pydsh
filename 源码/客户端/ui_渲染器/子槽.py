'''子槽的展开：把已登记条目按规格安放成坑，以及会话范围组件。

子槽包裹与根包裹共用 出口.槽位包裹，这里只补「同一个盒跨父级重画仍复用」
与「按 single / keyed / list / chain 逐个安放」两件事。
'''
from dataclasses import dataclass as 数据类
from ..ui_槽位 import 过期授权错误,槽位所有权错误#过期与所有权
from .异常 import 槽组装错误#装配失败
from .出口 import 槽位包裹#子槽包裹的基类
from .页面节点 import 读文档,建占位盒,收集节点,锚标签,建故障面
from .组件呈现 import 安放组件#登记变坑

__all__=[
    '取会话标识','拒绝重名',
    '条目选项','条目选项键','条目选项标识','条目选项顺序','行顺序','列表行',
    '绑定子槽','取子槽包裹','加子槽座位','造会话范围组件',
    '渲染条目','渲染出口内容','选链条目','渲染链结果','渲染列表格','子槽包裹',
]


def 取会话标识(引用):
    '会话引用上的标识。对象式引用读属性，字典式引用读键'
    if isinstance(引用,dict):
        return 引用.get('sessionId')
    return getattr(引用,'sessionId',None)


def 拒绝重名(主人,已有,收到):
    '后来的份额不能盖住已经发给组件的名字'
    if isinstance(收到,dict) is False:
        return
    for 名 in 收到:
        if 名 in 已有:
            raise 槽组装错误(主人+'收到了重名份额"'+str(名)+'"')


################################ 条目选项 ################################
#options 是登记时交来的 dict，缺席或形态不对都按「没有这一项」处理


def 条目选项(条目):
    '这一条登记留下的 options。缺席或形态不对都是 None'
    形=条目.get('options') if isinstance(条目,dict) else None
    return 形 if isinstance(形,dict) else None


def 条目选项键(条目):
    '按键槽里这一条占哪一格'
    形=条目选项(条目)
    return None if 形 is None else 形.get('key')


def 条目选项标识(条目):
    '列表槽里这一条的标识'
    形=条目选项(条目)
    return None if 形 is None else 形.get('id')


def 条目选项顺序(条目):
    '列表槽里的显示序。缺了是 0'
    形=条目选项(条目)
    if 形 is None or 'order' not in 形:
        return 0
    return 形['order']


def 行顺序(项):
    '列表行按 order 排'
    return 项.顺序


@数据类(frozen=True)
class 列表行:
    '列表槽里的一行。条目缺席表示这一格被遮蔽，要画干涸格'
    条目:object
    标识:object
    顺序:object


################################ 子槽绑定 ################################


def 绑定子槽(会话,主人,是工厂):
    '返回这一主人的 renderSlot 与 renderSlotChain'
    def 活着():
        '主人是否还在台账上'
        return 会话.当前宿主.工厂仍存活(主人) if 是工厂 else 会话.当前宿主.条目仍存活(主人)

    def 渲染子(子键,拥有方,选项,链):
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
        return 取子槽包裹(会话,主人,子键,份额,选项,内联).建()#同一主人同一键永远是同一个盒

    def 渲染槽(子键,拥有方,选项=None):
        '普通子槽'
        return 渲染子(子键,拥有方,选项,False)

    def 渲染链(子键,拥有方,选项=None):
        '链子槽'
        return 渲染子(子键,拥有方,选项,True)

    return 渲染槽,渲染链


def 取子槽包裹(会话,主人,子键,份额,选项,内联):
    '同一主人下的同一槽键取回同一个包裹。盒与坑表跟着包裹活，这一轮的份额换上去'
    键=(id(主人),子键)#主人身份加槽键。主人是条目或工厂定义，寿命由登记表管
    包裹=会话.读子槽包裹(键)
    if 包裹 is not None:
        包裹.拥有方=份额
        包裹.选项=选项
        包裹.声明内联=内联
        return 包裹
    包裹=子槽包裹(会话,子键,份额,选项,内联)
    包裹.键=键
    包裹.主人=主人#存住主人对象，id 不会被回收后复用给别的条目
    会话.记子槽包裹(键,包裹)
    return 包裹


def 加子槽座位(会话,主人,是工厂,座位):
    '有子声明才放 renderSlot。含链或非根子槽时再加对应座位'
    子表=主人.get('children') if isinstance(主人,dict) else None
    if isinstance(子表,dict) is False:
        return
    渲染槽,渲染链=绑定子槽(会话,主人,是工厂)
    座位['renderSlot']=渲染槽
    有链=any(isinstance(规格,dict) and 规格.get('kind')=='chain' for 规格 in 子表.values())
    有会话=any(isinstance(规格,dict) and 规格.get('scope')!='root' for 规格 in 子表.values())
    if 有链:
        座位['renderSlotChain']=渲染链
    if 有会话:
        座位['SessionProvider']=新建会话范围组件(会话)


def 新建会话范围组件(会话):
    '''一个 SessionProvider。调用时把子树标成某一份会话。

    子树没有会话就把它的包裹拆掉；有会话就换成那份绑定再重画。'''
    已有=会话.会话范围组件
    if 已有 is not None:
        return 已有

    def 范围组件(属性):
        '按这一次的子节点换会话绑定。换了会话就把旧的包裹放掉'
        显式=isinstance(属性,dict) and 属性.get('session') is not None
        if 显式:
            标识=取会话标识(属性['session'])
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
                    包裹.重画()
                else:
                    包裹.拆除()
        return 结果
    会话.会话范围组件=范围组件
    return 范围组件


################################ 条目渲染 ################################


def 渲染条目(会话,包裹,槽键,条目,作用域,会话标识,槽注入,拥有方,标识):
    '合成份额并把组件安放进它的坑，交回坑'
    座位={}
    座位['renderFactorySlot']=会话.工厂槽(条目)
    加子槽座位(会话,条目,False,座位)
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
    return 安放组件(包裹,(id(条目),标识),条目.get('component'),合并,槽键)


def 渲染出口内容(会话,包裹,文档,槽键,拥有方,选项,标签):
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
        return 渲染链结果(会话,槽键,None,选项,标签)
    作用域=规格.get('scope') if isinstance(规格,dict) else None
    会话标识=会话.当前会话标识
    if 作用域=='session' and 会话标识 is None:
        raise 槽组装错误('严格会话槽"'+str(槽键)+'"在没有会话标识的情况下被渲染')
    条目列表=宿主.读条目(槽键)
    槽注入=会话.读槽注入(规格.get('inject') if isinstance(规格,dict) else None)

    def 守卫(条目,拥有=None):
        '把一条登记安放进坑。安放失败时它自己交回故障面'
        拥有方值=拥有方 if 拥有 is None else 拥有
        if 作用域=='session':
            标识值=会话.当前会话标识
            if 标识值 is None:
                raise 槽组装错误(
                    '严格会话槽"'+str(槽键)+'"在没有会话标识的情况下被渲染')
            return 渲染条目(会话,包裹,槽键,条目,'session',标识值,槽注入,拥有方值,0)
        if 作用域=='session-maybe':
            #可选会话的壳交出的是节点，没有实例，所以重挂与否按会话标识判断
            标识值=会话.当前会话标识
            return 渲染条目(会话,包裹,槽键,条目,'session-maybe',
                标识值,槽注入,拥有方值,id(标识值) if 标识值 is not None else 0)
        return 渲染条目(会话,包裹,槽键,条目,'root',None,槽注入,拥有方值,0)

    def 干涸格():
        '这一格的登记被遮蔽时留下的占位'
        节点=建故障面(会话,标签,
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
            if 条目选项键(项)==条目键:
                条目=项
                break
        if 条目 is None:
            占用=any(条目选项键(项)==条目键 for 项 in 条目列表)
            if 占用:
                return 干涸格()
            return 选项.get('fallback') if isinstance(选项,dict) else None
        return 守卫(条目)
    if 种类=='chain':
        return 渲染链结果(会话,槽键,选链条目(会话,槽键,条目列表,拥有方,守卫),选项,标签)
    return 渲染列表格(宿主,槽键,条目列表,选项,守卫,干涸格)


def 选链条目(会话,槽键,条目列表,拥有方,守卫):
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


def 渲染链结果(会话,槽键,当选,选项,标签):
    '没有覆盖层时返回当选或回退。有覆盖层时回退留在原位'
    回退=选项.get('fallback') if isinstance(选项,dict) else None
    if not (isinstance(选项,dict) and 选项.get('overlay')):#普通链
        return 当选 if 当选 is not None else 回退
    显隐=当选 is not None#有当选就藏起回退
    锚=建占位盒(会话,标签,{'data-chain-overlay-fallback':str(槽键)},回退)
    if 显隐:
        挂进(锚,当选)
    return 锚


def 渲染列表格(宿主,槽键,条目列表,选项,守卫,干涸格):
    '列表槽：胜出的排在前面，被遮蔽的补成干涸格，按 order 排'
    行列表=[]
    行标识=set()
    for 条目 in 宿主.读取胜出(槽键):
        标识=条目选项标识(条目)
        行列表.append(列表行(条目,标识,条目选项顺序(条目)))
        行标识.add(标识)
    for 条目 in 条目列表:
        标识=条目选项标识(条目)
        if 标识 in 行标识:
            continue
        行标识.add(标识)
        行列表.append(列表行(None,标识,条目选项顺序(条目)))
    行列表.sort(key=行顺序)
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


################################ 子槽包裹 ################################


class 子槽包裹(槽位包裹):
    '子槽包裹。最外层不占布局，带 data-slot，已登记子项的坑在里面'
    def __init__(自身,会话,槽键,拥有方,选项,声明内联):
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

    def 建(自身):
        '''交出这个子槽的盒。盒建一次，此后每次只把它交回去。

        父级重画只是重新交回同一个盒，不重画里面的条目。槽里的条目各自
        按 __监听事件__ 刷新自己，不靠父级带着走。登记变更由订阅单独触发。'''
        if 自身.会话.已死:
            return 自身.盒
        宿主=自身.会话.当前宿主
        if 自身.盒 != None:
            return 自身.盒
        自身.标签=锚标签(宿主.读规格(自身.槽键),自身.声明内联)
        自身.认盒(读文档(自身.会话),
            建占位盒(自身.会话,自身.标签,{'data-slot':str(自身.槽键)}))
        自身.订变更(宿主,自身.槽键)
        规格=宿主.读规格(自身.槽键)
        作用域=规格.get('scope') if isinstance(规格,dict) else None
        仅回退=isinstance(自身.选项,dict) and 自身.选项.get('fallbackOnly')
        if 作用域=='session' and 自身.会话.当前会话标识 is None and not 仅回退:
            return 自身.盒#等 SessionProvider 换会话，那时由它调重画
        自身.重画()
        return 自身.盒

    def 画内容(自身):
        '按当前会话把这一轮该有的坑按顺序整批交给盒'
        自身.已画=True
        内容=渲染出口内容(自身.会话,自身,自身.文档,自身.槽键,自身.拥有方,自身.选项,自身.标签)
        自身.换成这一批(收集节点(内容))

    def 拆除(自身):
        '先从子槽包裹表摘掉自己，再走基类的退订与清盒'
        if 自身.已拆:
            return
        if 自身.键 is not None:
            自身.会话.忘子槽包裹(自身.键)
            自身.键=None
            自身.主人=None
        槽位包裹.拆除(自身)
