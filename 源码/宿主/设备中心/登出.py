'''一次设备登出里各签发方的编排。

同一台设备同时只跑一次登出。签发方在请求进行中报上新的凭据归属时补进本次请求，
这样不必等下一次请求；补进来的那一份本次不算确认，结果里记成失败。
目录在全部签发方给出结论之前一直留着那一行。
'''
import threading
from .异常 import 设备中心错误

__all__=['设备登出','公开详情检查','不可传']

不可传=object()#递归里表示这份值不能原样传出去


class 登记项:
    '一个签发方登记'
    __slots__=('名称','提供方')

    def __init__(自身,名称,提供方):
        '记下名称与提供方'
        自身.名称=名称
        自身.提供方=提供方


class 认领:
    '一个签发方在本次请求里的位置。状态是 owned、unsupported、failed 之一'
    __slots__=('登记','状态')

    def __init__(自身,登记,状态):
        '记下登记与状态'
        自身.登记=登记
        自身.状态=状态


class 活动请求:
    '一次还在跑的登出。改动表收集请求期间报上来的凭据归属'
    __slots__=('改动表',)

    def __init__(自身):
        '空改动表'
        自身.改动表={}


class 设备登出:
    '跨签发方的设备登出。目录在全部签发方给出结论前一直留着那一行'
    def __init__(自身,上下文,目标):
        '目标是目录侧的「登出完成」动作。它返回 None 表示这台设备不在目录里'
        自身.上下文=上下文
        自身.目标=目标
        自身.签发方表={}
        自身.进行中={}
        自身._锁=threading.RLock()

    def 登记(自身,签发方,提供方):
        '登记一个签发方。重名当场拒绝'
        with 自身._锁:
            if 签发方 in 自身.签发方表:
                raise 设备中心错误('设备登出签发方「'+签发方+'」已经登记','DEVICE_HUB_DUPLICATE')
            条目=登记项(签发方,提供方)
            自身.签发方表[签发方]=条目

        def 拆除():
            '卸下这一条登记'
            with 自身._锁:
                if 自身.签发方表.get(签发方) is 条目:
                    自身.签发方表.pop(签发方,None)
        return 拆除

    def 凭据变了(自身,签发方,设备标识):
        '签发方在请求进行中报上新的凭据归属时补进本次请求'
        with 自身._锁:
            条目=自身.签发方表.get(签发方)
            请求=自身.进行中.get(设备标识)
            if 条目 is None or 请求 is None:
                return
            请求.改动表[签发方]=条目

    def 关闭(自身):
        '所有者卸载后不再接受新的登出。已经在跑的那一次自己跑完'
        with 自身._锁:
            自身.签发方表.clear()

    def 请求(自身,设备标识):
        '向当前全部签发方发起一次登出。同一台设备同时只跑一次'
        with 自身._锁:
            if 设备标识 in 自身.进行中:
                return {'status':'rejected','reason':'in-progress'}
            请求=活动请求()
            自身.进行中[设备标识]=请求
            登记表=list(自身.签发方表.values())
        try:
            return 自身._派发(设备标识,登记表,请求.改动表)
        finally:
            with 自身._锁:
                自身.进行中.pop(设备标识,None)

    def _派发(自身,设备标识,登记表,改动表):
        '逐个问签发方是否认识这台设备，再逐个让它吊销'
        认领表=[]
        for 条目 in 登记表:
            结果=自身._核对(设备标识,条目)
            if 结果 is not None:
                认领表.append(结果)
        标记登出=自身.目标(设备标识)
        if len(认领表)==0:
            原因='no-known-issuer' if 标记登出 is not None else 'not-found'
            return {'status':'rejected','reason':原因}
        全是谢绝=True
        for 项 in 认领表:
            if 项.状态!='unsupported':
                全是谢绝=False
                break
        if 全是谢绝 is True:
            return {'status':'rejected','reason':'unsupported'}
        签发结果列表=[]
        for 项 in 认领表:
            签发结果列表.append(自身._吊销(设备标识,项))
        #请求期间才报上来的凭据：已经在这一轮里算过的跳过，其余记成失败或谢绝
        已有名=set()
        for 行 in 签发结果列表:
            已有名.add(行['issuer'])
        for 名称,条目 in list(改动表.items()):
            if 名称 in 已有名:
                continue
            归类=自身._归类(条目)
            状态='unsupported' if 归类.状态=='unsupported' else 'failed'
            签发结果列表.append({'issuer':名称,'state':状态})
        for 行 in 签发结果列表:
            if 行['state']!='revoked':
                return {'status':'failed','deviceId':设备标识,'issuers':签发结果列表}
        if 标记登出 is not None:
            标记登出()
        return {'status':'completed','deviceId':设备标识,'issuers':签发结果列表}

    def _归类(自身,条目):
        '按提供方的模式判断这一条是能吊销还是谢绝'
        with 自身._锁:
            仍在=自身.签发方表.get(条目.名称) is 条目
        if not 仍在:
            return 认领(条目,'failed')
        if 条目.提供方['mode']=='none':
            return 认领(条目,'unsupported')
        return 认领(条目,'owned')

    def _核对(自身,设备标识,条目):
        '问一次 ownsDevice。抛错记一条失败报告；不认识时返回 None'
        if 条目.提供方['mode']=='none':
            return 自身._归类(条目)
        try:
            认识=条目.提供方['ownsDevice'](设备标识)
        except Exception as 错误:
            自身._报告(条目,{'deviceId':设备标识,'issuer':条目.名称,'code':'DEVICE_HUB_OWNERSHIP_FAILED'},错误)
            return 认领(条目,'failed')
        if 认识 is not True:
            return None
        return 自身._归类(条目)

    def _吊销(自身,设备标识,项):
        '让一个签发方吊销它的凭据。抛错或详情不可传都算这一家失败'
        名称=项.登记.名称
        if 项.状态!='owned':
            return {'issuer':名称,'state':项.状态}
        with 自身._锁:
            仍在=自身.签发方表.get(名称) is 项.登记
        if not 仍在:
            return {'issuer':名称,'state':'failed'}
        try:
            结局=项.登记.提供方['revokeDevice'](设备标识)
        except Exception as 错误:
            自身._报告(项.登记,{'deviceId':设备标识,'issuer':名称,'code':'DEVICE_HUB_REVOKE_FAILED'},错误)
            return {'issuer':名称,'state':'failed'}
        详情=结局.get('details')
        if 详情 is None:
            return {'issuer':名称,'state':结局['state']}
        快照=公开详情检查(详情)
        if 快照 is 不可传:
            自身._报告(
                项.登记,
                {'deviceId':设备标识,'issuer':名称,'code':'DEVICE_HUB_INVALID_REVOKE_DETAILS'},
                设备中心错误('登出详情必须是无损 JSON，且不能含 __proto__ 键','DEVICE_HUB_INVALID_REVOKE_DETAILS'),
            )
            return {'issuer':名称,'state':'failed'}
        return {'issuer':名称,'state':结局['state'],'details':快照}

    def _报告(自身,条目,失败,原因):
        '把失败私下交给这一家签发方。登记已经卸掉时不再打扰它'
        with 自身._锁:
            仍在=自身.签发方表.get(条目.名称) is 条目
        if not 仍在:
            return
        try:
            条目.提供方['onLogoutFailed'](失败,原因)
        except Exception as 错误:
            自身.上下文.日志.警告('设备登出的失败报告没能送达',错误)


def 公开详情检查(详情):
    '公开详情必须是普通 JSON 对象。不能原样传出去时返回 不可传'
    return _可传(详情)


def _可传(值):
    '递归检查一份值能不能原样传到请求方'
    if 值 is None or isinstance(值,(bool,int,float,str)):
        return 值
    if isinstance(值,list):
        结果=[]
        for 项 in 值:
            检查=_可传(项)
            if 检查 is 不可传:
                return 不可传
            结果.append(检查)
        return 结果
    if isinstance(值,dict):
        结果={}
        for 键,项 in 值.items():
            #__proto__ 在远端解码时会被当成原型键，传出去就丢了这一项
            if not isinstance(键,str) or 键=='__proto__':
                return 不可传
            检查=_可传(项)
            if 检查 is 不可传:
                return 不可传
            结果[键]=检查
        return 结果
    return 不可传
