'''本机与浏览器的设备身份目录，以及它们的在线状态。

目录按设备标识存行，一次已认证连接在目录里占一条绑定。认证提供方登记连接，
识别来源负责把同一个人在不同连接上的登录归到同一台设备，登出签发方负责吊销凭据。
界面直接读这个服务，不经过线路协议，也不为浏览器另建一棵树。
'''
import threading
from uuid import uuid4 as 生成标识
from ...依赖.cordis import 服务
from .异常 import 设备目录不可用错误, 设备身份非法错误, 设备中心错误
from .识别 import 浏览器配置来源, 识别设备标识
from .浏览器详情 import 合并详情
from .观察 import 设备观察台
from .登出 import 设备登出
from .行 import 已登出, 绑定, 合并身份, 行投影, 新行
from .设备配置 import (
    轮询毫秒缺省, 轮询毫秒下限, 轮询毫秒上限, 设备行上限缺省, 主机标识变量,
    校验配置, 配置, 识别策略, 取消信号, 空动作,
)
from .设备登记面 import 设备登记面
from .设备属性面 import 设备属性面, 属性快照, 复制值, 不可传
from .设备在线面 import 设备在线面, 已取消, 取消检查

__all__=[
    '设备目录变了','设备中心','校验配置','配置',
    '轮询毫秒下限','轮询毫秒上限','轮询毫秒缺省','设备行上限缺省','主机标识变量',
    '识别策略','取消信号','空动作',
]

设备目录变了='device-hub/changed'#目录内容变了，界面按这条事实重读


class 设备中心(设备登记面, 设备属性面, 设备在线面, 服务):
    '设备目录：登记身份、认领同一台设备、发布在线状态、按签发方登出'
    依赖=[]
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '建空目录，并挂上内建的浏览器配置识别'
        super().__init__(上下文,'deviceHub')
        自身.配置=校验配置(配置值)
        自身.主机标识=主机标识变量.get()
        if 自身.主机标识 is None:
            #本仓单树没有连接服务，主机标识按目录实例生成：目录重载沿用，进程重启才换
            自身.主机标识=生成标识()
        自身.行表={}
        自身.属性主表={}
        自身.对等表={}
        自身.识别=None
        自身.识别代次=0
        自身._条件=threading.Condition()
        自身.已关闭=False
        自身.观察台=设备观察台(上下文)
        自身.登出=设备登出(上下文,自身._登出目标)
        if 自身.配置['browserProfileRecognition'] is True:
            自身._挂识别(识别策略(浏览器配置来源,自身._核验浏览器配置))

        def 安装寿命():
            '目录卸载时停掉全部观察与在线流'
            def 拆除():
                '先把目录标成关闭，再逐个放掉行'
                自身.已关闭=True
                with 自身._条件:
                    自身.识别=None
                    自身.识别代次+=1
                    自身._条件.notify_all()
                自身.观察台.关闭()
                for 行 in list(自身.行表.values()):
                    自身._释放行(行)
                自身.行表.clear()
                自身.对等表.clear()
                自身.登出.关闭()
            return 拆除
        上下文.副作用(安装寿命,'device-hub: directory lifetime')

    def _登记(自身, 对等, 登录, 来源):
        '建一条绑定并挂上目录'
        自身._断言可用()
        if 对等.已取消 is True:
            raise 设备目录不可用错误('这条连接已经取消','device-hub/unbound')
        if 对等 in 自身.对等表:
            from .异常 import 设备重复登记错误
            raise 设备重复登记错误('这条连接已经绑定了设备','DEVICE_HUB_DUPLICATE')
        上次标识=登录.get('上次设备标识')
        身份={键:值 for 键,值 in 登录.items() if 键!='上次设备标识'}
        登录毫秒=身份.get('loginAt')
        if 登录毫秒 is not None:
            if isinstance(登录毫秒,bool) or not isinstance(登录毫秒,int) or 登录毫秒<0:
                raise 设备身份非法错误(
                    '设备登录时刻必须是非负的 Unix 毫秒','DEVICE_HUB_INVALID_LOGIN_TIME')
        先前=自身.行表.get(身份['id'])
        行=先前 if 先前 is not None else 新行(身份)
        绑定项=绑定(行,dict(身份),来源)
        绑定项.上次设备标识=上次标识
        停止盒=[None]

        def 停止回调():
            '连接取消时结束这条绑定。安装期间还拿不到拆除器，所以按盒子取'
            拆除=停止盒[0]
            if callable(拆除):
                拆除()

        def 安装():
            '把绑定挂进行、挂进连接表，并挂上连接寿命'
            自身._挂上(绑定项,行,身份)
            自身.对等表[对等]=绑定项
            if 对等.信号 is not None:
                对等.信号.addEventListener('abort',停止回调,{'once':True})
                绑定项.摘听=停止回调
            return 自身._摘下绑定(绑定项,对等)
        停止=自身.上下文.副作用(安装,'device-hub: verified Peer')
        停止盒[0]=停止
        绑定项.停止=停止
        事件=[]
        if 自身.观察台.有生命周期观察:
            if 先前 is None:
                事件.append({'type':'added','device':行投影(行)})
            事件.append({'type':'bound','deviceId':身份['id'],'peerId':对等.标识})
        自身._发布变更(事件,身份['id'])
        return 停止

    def _挂上(自身, 绑定项, 行, 身份):
        '把这一份身份并进这一行，并收下它在目录里的位置'
        行.身份=合并身份(行.身份,身份)
        if 绑定项.来源=='provider':
            行.离身详情=None
        登录毫秒=身份.get('loginAt')
        if 登录毫秒 is not None and (行.最近登录毫秒 is None or 登录毫秒>行.最近登录毫秒):
            行.最近登录毫秒=登录毫秒
        #每次绑定换一个新代次，旧的登出标记不会盖住后来的登录
        行.登录代次=object()
        if 行.占位 is True:
            行.占位=绑定项.来源=='login' and 绑定项.识别来源 is None
        行.绑定集.add(绑定项)
        绑定项.行=行
        自身.行表[身份['id']]=行
        for 撤走 in list(行.待批):
            撤走()

    def _摘下绑定(自身, 绑定项, 对等):
        '解绑：摘连接，必要时删行或裁掉最久没连的行'
        if 对等.信号 is not None and 绑定项.摘听 is not None:
            对等.信号.removeEventListener('abort',绑定项.摘听)
            绑定项.摘听=None
        当前=绑定项.行
        设备标识=当前.身份['id']
        当前.绑定集.discard(绑定项)
        自身.对等表.pop(对等,None)
        事件=[{'type':'unbound','deviceId':设备标识,'peerId':对等.标识}]
        if len(当前.绑定集)==0:
            if 绑定项.页面详情 is not None:
                当前.离身详情=合并详情(绑定项.页面详情,当前.离身详情)
            #占位行在最后一个登录离开时退场；登录已认到别的设备时这一格也退场
            if 当前.占位 is True and (当前.已连接 is not True or 自身._有先前可列(绑定项) is True):
                自身.行表.pop(设备标识,None)
                事件.append({'type':'removed','deviceId':设备标识})
            else:
                自身._裁空行(事件)
        自身._发布变更(事件,设备标识)
        绑定项.已结束=True
        with 自身._条件:
            自身._条件.notify_all()

    def _裁空行(自身, 事件):
        '空行超过上限时从最旧的开始删'
        空行=自身._空行()
        超出=len(空行)-自身.配置['maxDevices']
        if 超出<=0:
            return
        for 行 in 空行[:超出]:
            自身.行表.pop(行.身份['id'],None)
            自身._释放行(行)
            事件.append({'type':'removed','deviceId':行.身份['id']})

    def _认领(自身, 对等, 绑定项, 来源, 键):
        '把一条登录归到来源推出的设备上'
        if 绑定项.来源=='provider':
            return None
        if not isinstance(键,str) or 键=='':
            raise 设备身份非法错误(
                '设备识别需要一个非空的键','DEVICE_HUB_INVALID_RECOGNITION')
        标识=识别设备标识(来源,键)
        先前=绑定项.行
        if 绑定项.识别来源 is not None and 先前.身份['id']!=标识:
            raise 设备中心错误(
                '这条登录已经认到了另一台设备','device-hub/recognition-conflict')
        绑定项.识别来源=来源
        if 先前.身份['id']==标识:
            先前.占位=False
            自身._发布设备(标识)
            return None
        先前.绑定集.discard(绑定项)
        身份=dict(绑定项.登记身份)
        身份['id']=标识
        已有=自身.行表.get(标识)
        设备=已有 if 已有 is not None else 新行(身份)
        退掉=先前.占位 is True and len(先前.绑定集)==0
        if 退掉 is True:
            自身.行表.pop(先前.身份['id'],None)
            自身._合并属性(设备,先前)
        if 绑定项.见过网关 is True:
            设备.已连接=True
        自身._挂上(绑定项,设备,身份)
        事件=[]
        if 已有 is None and 自身.观察台.有生命周期观察:
            事件.append({'type':'added','device':行投影(设备)})
        事件.append({'type':'identified','previousId':先前.身份['id'],'deviceId':标识,
            'peerId':对等.标识})
        if 退掉 is True:
            事件.append({'type':'removed','deviceId':先前.身份['id']})
        自身._裁空行(事件)
        自身._发布变更(事件,先前.身份['id'],标识)
        return None

    def _合并属性(自身, 设备, 登录行):
        '把被并掉的登录行上的属性搬到设备上。同名键按登记的合并规则取舍'
        from .登出 import 公开详情检查
        for 键,登录值 in 登录行.属性表.items():
            if 键 not in 设备.属性表:
                设备.属性表[键]=登录值
                continue
            主=自身.属性主表.get(键)
            合并=None if 主 is None else 主.get('merge')
            if 合并 is None:
                continue
            try:
                结果=合并(复制值(设备.属性表[键]),复制值(登录值))
            except Exception as 错误:
                自身.上下文.日志.警告('设备属性「'+键+'」没能合并，识别设备保留原值',错误)
                continue
            检查=公开详情检查(结果)
            if 检查 is 不可传:
                自身.上下文.日志.警告('设备属性「'+键+'」的合并结果传不出去，识别设备保留原值')
                continue
            设备.属性表[键]=检查

    def _清属性键(自身, 键):
        '从每一行上摘掉这个属性键，变过的重新发布'
        变过=[]
        for 标识,行 in list(自身.行表.items()):
            if 键 in 行.属性表:
                del 行.属性表[键]
                变过.append(标识)
        for 标识 in 变过:
            自身._发布设备(标识)

    def _挂识别(自身, 策略):
        '换掉当前识别来源，并叫醒在等的在线流'
        with 自身._条件:
            自身.识别=策略
            自身.识别代次+=1
            自身._条件.notify_all()

    def _投影(自身, 标识):
        '读一台设备的投影，不看目录是否已关闭'
        行=自身.行表.get(标识)
        if 行 is None:
            return None
        return 行投影(行)

    def _发布设备(自身, 标识):
        '发布一台设备的最新投影，变了就让界面知道'

        def 读投影():
            '读这一台设备当前的投影'
            return 自身._投影(标识)
        变过=自身.观察台.发布设备(标识,读投影)
        if 变过 is True:
            自身.上下文.广播(设备目录变了)

    def _发布变更(自身, 事件表, *标识):
        '发布一批成员变更，并顺带发布涉及的行。行内容变了就广播一次'
        待查=list(标识)
        for 事件 in 事件表:
            if 事件['type']=='removed':
                待查.append(事件['deviceId'])
        见过=set()
        唯一=[]
        for 一项 in 待查:
            if 一项 in 见过:
                continue
            见过.add(一项)
            唯一.append(一项)

        def 发布():
            '先发成员变更，再发每一行的内容'
            自身.观察台.发布(事件表)
            for 一项 in 唯一:
                自身._发布设备(一项)
        自身.观察台.批量(发布)


default=设备中心
