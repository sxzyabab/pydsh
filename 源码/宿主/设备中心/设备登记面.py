'设备中心的登记与查询面：登记设备、登记登录、待批、查绑定、在线流与识别'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .异常 import (
    设备中心错误,设备目录不可用错误,设备身份非法错误,设备重复登记错误,
)
lazy from .识别 import 识别工具
lazy from .浏览器详情 import 详情合并工具,平台名上限,型号上限
lazy from .浏览器请求 import 浏览器请求工具
lazy from .设备配置 import 识别策略,拆除工具
lazy from .行 import 登录中,已登出,行工具
lazy from .类型 import (
    设备列表,设备登录,设备身份,识别登记柄,设备移除事件,设备加入事件,设备目录行,
    设备浏览器,浏览器详情,
)

__all__=['设备登记面']

class 设备登记面:
    '登记、认领与查询设备行'

    def 登记设备(自身,对等:object,身份:设备身份)->object:
        '登记一条已核验的固定设备身份，返回结束这条绑定的拆除器'
        return 自身._登记(对等,设备登录(身份),'provider')

    def 登记登录(自身,对等:object,登录:设备登录)->object:
        '登记一次已准入的登录。识别之后可以归到已存在的设备'
        绑定项=自身.对等表[对等] if 对等 in 自身.对等表 else None
        if 绑定项 is None:
            return 自身._登记(对等,登录,'login')
        if 绑定项.来源=='provider' or 绑定项.登记身份.标识!=登录.身份.标识:
            raise 设备重复登记错误('这条连接已经绑定了别的设备','DEVICE_HUB_DUPLICATE')
        绑定项.上次设备标识=登录.上次设备标识
        if 绑定项.登录毫秒 is None:
            绑定项.登录毫秒=登录.登录毫秒
        登记上报=登录.身份
        绑定项.登记身份=绑定项.登记身份.合并(设备身份(
            绑定项.登记身份.标识,绑定项.登记身份.种类,绑定项.登记身份.安全,
            登记上报.型号,登记上报.平台,登记上报.平台版本,登记上报.浏览器,
        ))
        目录行=绑定项.行
        目录行.身份=目录行.身份.合并(设备身份(
            目录行.身份.标识,目录行.身份.种类,目录行.身份.安全,
            登记上报.型号,登记上报.平台,登记上报.平台版本,登记上报.浏览器,
        ))
        自身._发布设备(目录行.身份.标识)
        return None

    def 待批(自身,设备:设备身份)->可调用:
        '先占一行，等审批通过后由绑定取代。设备已有活跃行或到上限时什么也不做'
        先前=自身.行表[设备.标识] if 设备.标识 in 自身.行表 else None
        if 先前 is not None and 先前.登录代次!=登录中:
            return 拆除工具.空动作
        if 先前 is None and len(自身._空行())>=自身.配置.最大设备数:
            return 拆除工具.空动作
        目录行=先前 if 先前 is not None else 行工具.新行(设备)
        自身.行表[设备.标识]=目录行
        已撤=False

        def 撤走():
            '撤掉这次待批。没有别的待批者时整行删掉'
            nonlocal 已撤
            if 已撤 is True:
                return
            已撤=True
            目录行.待批.discard(撤走)
            if 目录行.登录代次==登录中 and len(目录行.待批)==0 and 设备.标识 in 自身.行表 and 自身.行表[设备.标识] is 目录行:
                自身.行表.pop(设备.标识,None)
                自身._发布变更([设备移除事件('removed',设备.标识)])

        def 安装()->可调用:
            '把这次待批记进行里，拆除时撤走'
            目录行.待批.add(撤走)
            return 撤走
        自身.上下文.副作用(安装,'device-hub: pending applicant')
        if 先前 is None:
            事件=[]
            if 自身.观察台.有生命周期观察:
                事件=[设备加入事件('added',行工具.行投影(目录行))]
            自身._发布变更(事件,设备.标识)
        return 撤走

    def 查绑定(自身,对等:object)->设备目录行|None:
        '这条连接登记的设备，解绑后返回 None'
        绑定项=自身.对等表[对等] if 对等 in 自身.对等表 else None
        if 绑定项 is None:
            return None
        return 行工具.行投影(绑定项.行)

    def 有在线(自身,对等:object)->bool:
        '这条连接上有没有开着的浏览器在线流'
        绑定项=自身.对等表[对等] if 对等 in 自身.对等表 else None
        if 绑定项 is None:
            return False
        return 绑定项.连接数>0

    def 取设备(自身,标识:str)->设备目录行|None:
        '按标识读目录里的一行，含待批与解绑后仍保留的设备'
        自身._断言可用()
        目录行=自身.行表[标识] if 标识 in 自身.行表 else None
        if 目录行 is None:
            return None
        return 行工具.行投影(目录行)

    def 列设备(自身,对等:object=None)->设备列表:
        '所有者可见的整份目录。调用方不是所有者时拒绝'
        if 对等 is not None and 对等.是所有者 is not True:
            raise 设备目录不可用错误('列设备需要已认证的所有者','device-hub/owner-required')
        自身._断言可用()
        设备=[]
        for 目录行 in 自身.行表.values():
            if 目录行.登录代次==已登出:
                可列=False
            elif 目录行.占位 is not True or len(目录行.绑定集)==0:
                可列=True
            else:
                可列=False
                for 一条 in 目录行.绑定集:
                    #登录已经被认到别的设备上时，这一格暂时让位给那台设备
                    if 自身._有先前可列(一条) is not True:
                        可列=True
                        break
            if 可列 is True:
                设备.append(行工具.行投影(目录行))
        return 设备列表(自身.主机标识,自身._当前设备(对等),tuple(设备),自身.配置.轮询毫秒)

    def 在线流(自身,对等:object):
        '为这条连接保持一条在线流。识别来源变化时再交一帧'
        自身._断言可用()
        绑定项=自身.对等表[对等] if 对等 in 自身.对等表 else None
        if 绑定项 is None:
            raise 设备目录不可用错误('这条连接没有登记设备','device-hub/unbound')
        return 自身._在线帧(绑定项)

    def 上报详情(自身,对等:object,详情:object):
        '把页面采集的展示字段叠到这条登录上'
        自身._断言可用()
        绑定项=自身.对等表[对等] if 对等 in 自身.对等表 else None
        if 绑定项 is None:
            raise 设备目录不可用错误('这条连接没有登记设备','device-hub/unbound')
        if 绑定项.来源!='login' or (对等.交互 is not None and 对等.交互!='answer') or 绑定项.连接数==0:
            raise 设备目录不可用错误(
                '浏览器详情需要有在线流且能应答的登录连接','device-hub/browser-report-unavailable')
        上报=详情
        if type(上报) is not dict:
            页面=None
        else:
            平台=None
            页面=None
            不合格=False
            if 'platform' in 上报 and 上报['platform'] is not None:
                平台=上报['platform']
                if not 详情合并工具.是干净文本(平台,平台名上限) or 平台.strip()=='':
                    不合格=True
            平台版本=None
            if not 不合格 and 'platformVersion' in 上报 and 上报['platformVersion'] is not None:
                平台版本=上报['platformVersion']
                if not 详情合并工具.是版本号(平台版本):
                    不合格=True
            型号=None
            if not 不合格 and 'model' in 上报 and 上报['model'] is not None:
                型号=上报['model']
                if not 详情合并工具.是干净文本(型号,型号上限):
                    不合格=True
            浏览器原始=None
            if not 不合格 and 'browser' in 上报:
                浏览器原始=上报['browser']
            浏览器=None
            if not 不合格 and 浏览器原始 is not None:
                if type(浏览器原始) is not dict:
                    不合格=True
                elif 'name' not in 浏览器原始:
                    不合格=True
                else:
                    名称=浏览器原始['name']
                    if not 详情合并工具.是干净文本(名称,型号上限):
                        不合格=True
                    else:
                        版本=None
                        if 'version' in 浏览器原始 and 浏览器原始['version'] is not None:
                            版本=浏览器原始['version']
                            if not 详情合并工具.是版本号(版本):
                                不合格=True
                        if not 不合格:
                            浏览器=设备浏览器(详情合并工具.目录浏览器名(名称),版本)
            平板=False
            if not 不合格 and 'desktopModeIPad' in 上报 and 上报['desktopModeIPad'] is True:
                平板=True
            if not 不合格 and 平板 and not 详情合并工具.同一平台(平台,'iOS'):
                不合格=True
            if not 不合格 and 平台 is None and (型号 is not None or 平台版本 is not None):
                不合格=True
            if not 不合格:
                公布型号=浏览器请求工具.读浏览器型号(型号)
                页面=浏览器详情(平台,平台版本,公布型号,浏览器,平板)
        if 页面 is None:
            raise 设备身份非法错误('浏览器展示字段不合法','device-hub/invalid-browser-report')
        绑定项.页面详情=详情合并工具.合并详情(页面,绑定项.页面详情)
        自身._发布设备(绑定项.行.身份.标识)

    def 上报识别(自身,对等:object,来源:str,证据:object):
        '把客户端证据交给当前识别来源核验，核验通过就认领这台设备'
        自身._断言可用()
        绑定项=自身.对等表[对等] if 对等 in 自身.对等表 else None
        if 绑定项 is None:
            raise 设备目录不可用错误('这条连接没有登记设备','device-hub/unbound')
        策略=自身.识别
        if (策略 is None or 策略.来源!=来源 or 策略.核验 is None
                or 绑定项.识别来源 not in (None,策略.来源)):
            raise 设备目录不可用错误(
                '这个识别来源不接受这条连接的证据','device-hub/recognition-unavailable')
        if 绑定项.来源=='provider':
            return None
        键=策略.核验(对等,证据)
        if 自身.识别 is not 策略 or 对等 not in 自身.对等表 or 自身.对等表[对等] is not 绑定项:
            raise 设备目录不可用错误(
                '识别来源或连接绑定已经变了','device-hub/recognition-unavailable')
        if 键 is not None:
            自身._认领(对等,绑定项,来源,键)
        return None

    def 登记识别(自身,来源:str,核验:可调用|None=None)->识别登记柄:
        '登记唯一一个能认领登录的宿主识别来源，交回可报告识别结果的作用域句柄'
        自身._断言可用()
        if not isinstance(来源,str) or 来源=='':
            raise 设备身份非法错误('识别来源需要一个名字','DEVICE_HUB_INVALID_RECOGNITION')
        if 自身.识别 is not None:
            raise 设备重复登记错误('已经有一个识别来源在生效','DEVICE_HUB_DUPLICATE')
        策略=识别策略(来源,核验)
        自身._挂识别(策略)

        def 撤识别():
            '撤掉这一条识别登记'
            if 自身.识别 is 策略:
                自身._挂识别(None)
        拆除=自身.上下文.副作用(撤识别,'device-hub: recognition')

        def 认领(对等:object,键:str):
            '把一条已核验的键报给目录'
            自身._断言可用()
            if 自身.识别 is not 策略:
                raise 设备目录不可用错误('这次识别登记已经结束','DEVICE_HUB_RECOGNITION_UNAVAILABLE')
            绑定项=自身.对等表[对等] if 对等 in 自身.对等表 else None
            if 绑定项 is None:
                raise 设备目录不可用错误('识别需要已绑定的连接','DEVICE_HUB_UNBOUND')
            自身._认领(对等,绑定项,来源,键)

        def 拆除句柄():
            '撤掉登记'
            拆除()
        return 识别登记柄(认领,拆除句柄)

    def _核验浏览器配置(自身,对等:object,证据:object)->str:
        '内建的浏览器配置核验：证据必须是来源私有的 UUIDv4'
        if not 识别工具.是浏览器配置键(证据):
            raise 设备中心错误('浏览器配置键不合法','device-hub/invalid-profile')
        return 证据
