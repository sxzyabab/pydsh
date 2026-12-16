'''页面上的设备描述：同步读一页的 User-Agent 与浏览器特性。

读哪一页由调用方给窗口；没有给窗口时才按发起页找。找不到页面时按「没有浏览器
接口」处理，交回一份只带缺失原因的描述，而不是抛错——调用方只想知道能读到什么。
'''
from ..ui_入口 import 发起页
from ...宿主.设备中心 import 读浏览器用户代理
from .类型 import 可选字段

__all__=['读页面设备信息']


def 读页面设备信息(窗口=None):
    '同步读这一页可用的设备描述。不在页面里时整份都是缺失'
    if 窗口 is None:
        页=发起页()
        窗口=None if 页 is None else 页.窗口
    环境=None if 窗口 is None else 窗口.navigator
    if 环境 == None:
        结果={'source':'browser','missing':{},'evidence':{}}
        for 字段 in 可选字段:
            结果['missing'][字段]='unsupported'
        return 结果
    用户代理=环境.userAgent
    if not isinstance(用户代理,str):
        用户代理=''
    描述=读浏览器用户代理(用户代理)
    #osBuild 是内核构建号，界面描述不接受它
    描述.pop('osBuild',None)
    平板=_是桌面模式平板(环境,描述)
    if 平板 is True:
        描述['platform']='iOS'
        描述['formFactor']='tablet'
        描述.pop('osVersion',None)
    结果={'source':'browser','missing':{},'evidence':{}}
    for 字段,值 in 描述.items():
        结果[字段]=值
    for 字段 in 可选字段:
        if 字段 not in 描述:
            结果['missing'][字段]='unavailable'
        elif 平板 is True and 字段 in ('platform','formFactor'):
            #这两个字段由页面特性改写，不是 UA 直接读出的
            结果['evidence'][字段]='browser-feature'
        else:
            结果['evidence'][字段]='user-agent'
    return 结果


def _是桌面模式平板(环境,描述):
    '桌面版 UA 的 iPad：平台写成 MacIntel、多点触控、且页面有 standalone'
    if 环境.platform!='MacIntel':
        return False
    触点数=环境.maxTouchPoints
    if isinstance(触点数,bool) or not isinstance(触点数,(int,float)) or 触点数<=1:
        return False
    if 描述.get('platform')!='macOS':
        return False
    独立=环境.standalone
    return isinstance(独立,bool)
