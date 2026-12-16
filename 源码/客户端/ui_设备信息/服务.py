'''deviceInfo 服务：按需读当前页面的浏览器描述。

只读不存。谁要就现读一次，调用方自己决定怎么用或怎么存。
'''
from ...依赖.cordis import 服务
from .浏览器采集 import 读页面设备信息

__all__=['设备信息服务']


class 设备信息服务(服务):
    '当前页面的浏览器描述。不在页面里时整份都是缺失'
    依赖=[]

    def __init__(自身,上下文):
        '以 deviceInfo 登记'
        super().__init__(上下文,'deviceInfo')

    def 读客户端信息(自身):
        '同步读当前页可用的设备描述'
        return 读页面设备信息()
