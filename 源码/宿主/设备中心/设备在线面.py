'设备中心的在线状态、凭据登出与取消检查'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import threading
lazy from uuid import uuid4 as 生成标识
lazy from .异常 import 设备中心错误,设备目录不可用错误,设备身份非法错误
lazy from .类型 import 来源保留名,在线状态,在线帧,登出结果,登出提供方
lazy from .行 import 已登出,绑定,设备行

__all__=['设备在线面']

class 设备在线面:
    '在线流、登出编排与内部记账'

    def 登记在线(自身,对等:object,来源:str,打开:可调用)->object:
        '登记一条提供方在线流。交回拆除器，它摘掉这条流的状态'
        自身._断言可用()
        绑定项=自身.对等表[对等] if 对等 in 自身.对等表 else None
        if 绑定项 is None:
            raise 设备目录不可用错误('在线状态需要已绑定的连接','DEVICE_HUB_UNBOUND')
        if 来源 in 来源保留名:
            raise 设备身份非法错误(f'在线来源「{来源}」由设备中心保留','DEVICE_HUB_RESERVED_SOURCE')
        标识=生成标识()
        结束=threading.Event()

        def 撤掉():
            '摘掉这条流的状态。重复调用是空操作'
            if 标识 in 绑定项.状态表:
                绑定项.状态表.pop(标识,None)
                自身._发布设备(绑定项.行.身份.标识)

        def 消费():
            '逐项把状态写成这条流的当前值'
            流=None
            try:
                流=iter(打开())
                for 状态 in 流:
                    if 结束.is_set() is True:
                        break
                    绑定项.状态表[标识]=在线状态(来源,状态,标识)
                    自身._发布设备(绑定项.行.身份.标识)
            except Exception as 错误:
                if 结束.is_set() is not True:
                    自身.上下文.日志.警告(f'设备中心：在线来源「{来源}」失败',错误)
            finally:
                if 流 is not None:
                    流.close()
                自身.观察台.批量(撤掉)
                结束.set()

        def 安装()->可调用:
            '开线程消费这一条流，拆除时让它收尾'
            线程=threading.Thread(target=消费,daemon=True)
            线程.start()

            def 拆除():
                '让流收尾，并等它把状态摘干净'
                结束.set()
                结束.wait()
            return 拆除
        return 自身.上下文.副作用(安装,'device-hub: provider presence')

    def 登记登出签发方(自身,签发方:str,提供方:登出提供方)->object:
        '登记一个能吊销自己凭据的签发方'
        自身._断言可用()

        def 安装()->可调用:
            '进入作用域时登记，离开时摘掉'
            return 自身.登出.登记(签发方,提供方)
        return 自身.上下文.副作用(安装,'device-hub: logout provider')

    def 通知凭据变更(自身,签发方:str,设备标识:str):
        '签发方把一条凭据归到某台设备时同步报一声，进行中的登出会把它算进来'
        自身.登出.凭据变了(签发方,设备标识)

    def 请求登出(自身,对等:object,设备标识:str)->登出结果:
        '请求吊销另一台设备的凭据。调用方自己必须已经是一台可识别的设备'
        自身._断言可用()
        当前=自身._当前设备(对等)
        if 当前 is None:
            raise 设备目录不可用错误(
                '管理登出需要一台可识别的设备','device-hub/device-required')
        if 当前==设备标识:
            raise 设备中心错误('另一台设备才能管理这台设备','device-hub/current-device')
        if 对等 is not None and 对等.是所有者 is not True:
            raise 设备目录不可用错误('管理登出需要已认证的所有者','device-hub/owner-required')
        return 自身.登出.请求(设备标识)

    def _断言可用(自身):
        '目录已经卸载时拒绝新动作'
        if 自身.已关闭 is True:
            raise 设备目录不可用错误(
                '设备目录不可用','device-hub/disposed',{'retryAfterMs':自身.配置.轮询毫秒})

    def _当前设备(自身,对等:object)->str|None:
        '这条连接认到的设备。没绑定或登录还没被识别时是 None'
        if 对等 is None or 对等.已取消 is True:
            return None
        绑定项=自身.对等表[对等] if 对等 in 自身.对等表 else None
        if 绑定项 is None:
            return None
        if 绑定项.来源=='login' and 绑定项.识别来源 is None:
            return None
        return 绑定项.行.身份.标识

    def _有先前可列(自身,绑定项:绑定)->bool:
        '这条登录上次记录的设备还在目录里且可列'
        先前标识=绑定项.上次设备标识
        if 先前标识 is None:
            return False
        先前=自身.行表[先前标识] if 先前标识 in 自身.行表 else None
        if 先前 is None:
            return False
        return 先前.占位 is not True and 先前.登录代次!=已登出

    def _空行(自身)->list:
        '一条绑定都没有的行'
        结果=[]
        for 目录行 in 自身.行表.values():
            if len(目录行.绑定集)==0:
                结果.append(目录行)
        return 结果

    def _释放行(自身,目录行:设备行):
        '撤掉这一行上还在等的一切'
        for 撤走 in list(目录行.待批):
            撤走()
        for 绑定项 in list(目录行.绑定集):
            停止=绑定项.停止
            if callable(停止):
                停止()

    def _在线帧(自身,绑定项:绑定):
        '在线流的主体。识别来源变化时再交一帧，连接结束时收尾'
        with 自身._条件:
            绑定项.连接数+=1
            绑定项.见过网关=True
            绑定项.行.已连接=True
        try:
            自身._发布设备(绑定项.行.身份.标识)
            while 绑定项.已结束 is not True and 自身.已关闭 is not True:
                策略=自身.识别
                识别名=None
                if (策略 is not None and 策略.核验 is not None and 绑定项.来源=='login'
                        and 绑定项.识别来源 in (None,策略.来源)):
                    识别名=策略.来源
                yield 在线帧(自身.主机标识,识别名)
                with 自身._条件:
                    代次=自身.识别代次
                    while (自身.识别代次==代次 and 绑定项.已结束 is not True
                            and 自身.已关闭 is not True):
                        自身._条件.wait()
        finally:
            with 自身._条件:
                绑定项.连接数-=1
                自身._条件.notify_all()
            自身._发布设备(绑定项.行.身份.标识)

    def _登出目标(自身,标识:str)->可调用|None:
        '给登出编排用的「登出完成」动作。设备不在目录里时为 None'
        目录行=自身.行表[标识] if 标识 in 自身.行表 else None
        if 目录行 is None or 目录行.登录代次==已登出:
            return None
        代次=目录行.登录代次

        def 标记():
            '最后一次绑定离开后才把这一行标成已登出'
            if 目录行.登录代次 is 代次 and len(目录行.绑定集)==0:
                目录行.登录代次=已登出
        return 标记
