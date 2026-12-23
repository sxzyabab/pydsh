'Telegram 平台插件的入口：打开 im_telegram 域并对外提供 telegram-store'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字典字段
from .存储 import telegram域声明,telegram存储
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['即时通讯telegram存储插件']


class 即时通讯telegram存储插件:
    '打开 im_telegram 域并对外提供 telegram-store，域随插件一起关闭'
    依赖=['credentials','storageDomain']
    Config=字典字段()

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        域=上下文.storageDomain.open(telegram域声明)

        def 寿命():
            '先撤服务再关域，摘服务时域还开着'
            撤销=上下文.提供服务('telegram-store',telegram存储(上下文,域))

            def 拆除():
                撤销()
                域.close()
            return 拆除
        上下文.副作用(寿命,'im-telegram-store')
