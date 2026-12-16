'设备中心的登记与查询面：登记设备、登记登录、待批、查绑定、在线流与识别'
from .异常 import (
    设备中心错误, 设备目录不可用错误, 设备身份非法错误, 设备重复登记错误,
)
from .识别 import 是浏览器配置键
from .浏览器详情 import 读上报, 合并详情
from .设备配置 import 识别策略, 空动作
from .行 import 登录中, 合并身份, 行投影, 是行可列, 新行
from .类型 import 造列表

__all__=['设备登记面']

class 设备登记面:
    '登记、认领与查询设备行'

    def 登记设备(自身, 对等, 身份):
        '登记一条已核验的固定设备身份，返回结束这条绑定的拆除器'
        return 自身._登记(对等,身份,'provider')

    def 登记登录(自身, 对等, 登录):
        '登记一次已准入的登录。识别之后可以归到已存在的设备'
        绑定项=自身.对等表.get(对等)
        if 绑定项 is None:
            return 自身._登记(对等,登录,'login')
        if 绑定项.来源=='provider' or 绑定项.登记身份.get('id')!=登录.get('id'):
            raise 设备重复登记错误('这条连接已经绑定了别的设备','DEVICE_HUB_DUPLICATE')
        绑定项.上次设备标识=登录.get('上次设备标识')
        原登录毫秒=绑定项.登记身份.get('loginAt')
        合并=合并身份(绑定项.登记身份,{**登录,'kind':绑定项.登记身份['kind'],
            'secure':绑定项.登记身份['secure']})
        if 原登录毫秒 is not None:
            #再次登记同一个登录时，原始登录时刻保持不变
            合并['loginAt']=原登录毫秒
        绑定项.登记身份=合并
        行=绑定项.行
        行.身份=合并身份(行.身份,{**登录,'id':行.身份['id'],
            'kind':行.身份['kind'],'secure':行.身份['secure']})
        自身._发布设备(行.身份['id'])
        return None

    def 待批(自身, 设备):
        '先占一行，等审批通过后由绑定取代。设备已有活跃行或到上限时什么也不做'
        先前=自身.行表.get(设备['id'])
        if 先前 is not None and 先前.登录代次!=登录中:
            return 空动作
        if 先前 is None and len(自身._空行())>=自身.配置['maxDevices']:
            return 空动作
        行=先前 if 先前 is not None else 新行(设备)
        自身.行表[设备['id']]=行
        已撤=[False]

        def 撤走():
            '撤掉这次待批。没有别的待批者时整行删掉'
            if 已撤[0] is True:
                return
            已撤[0]=True
            行.待批.discard(撤走)
            if 行.登录代次==登录中 and len(行.待批)==0 and 自身.行表.get(设备['id']) is 行:
                自身.行表.pop(设备['id'],None)
                自身._发布变更([{'type':'removed','deviceId':设备['id']}])

        def 安装():
            '把这次待批记进行里，拆除时撤走'
            行.待批.add(撤走)
            return 撤走
        自身.上下文.副作用(安装,'device-hub: pending applicant')
        if 先前 is None:
            事件=[{'type':'added','device':行投影(行)}] if 自身.观察台.有生命周期观察 else []
            自身._发布变更(事件,设备['id'])
        return 撤走

    def 查绑定(自身, 对等):
        '这条连接登记的设备，解绑后返回 None'
        绑定项=自身.对等表.get(对等)
        if 绑定项 is None:
            return None
        return 行投影(绑定项.行)

    def 有在线(自身, 对等):
        '这条连接上有没有开着的浏览器在线流'
        绑定项=自身.对等表.get(对等)
        if 绑定项 is None:
            return False
        return 绑定项.连接数>0

    def 取设备(自身, 标识):
        '按标识读目录里的一行，含待批与解绑后仍保留的设备'
        自身._断言可用()
        行=自身.行表.get(标识)
        if 行 is None:
            return None
        return 行投影(行)

    def 列设备(自身, 对等=None):
        '所有者可见的整份目录。调用方不是所有者时拒绝'
        if 对等 is not None and 对等.是所有者 is not True:
            raise 设备目录不可用错误('列设备需要已认证的所有者','device-hub/owner-required')
        自身._断言可用()
        设备=[]
        for 行 in 自身.行表.values():
            if 是行可列(行,自身._有先前可列) is True:
                设备.append(行投影(行))
        return 造列表(自身.主机标识,自身._当前设备(对等),设备,自身.配置['pollIntervalMs'])

    def 在线流(自身, 对等, 信号=None):
        '为这条连接保持一条在线流。识别来源变化时再交一帧'
        自身._断言可用()
        绑定项=自身.对等表.get(对等)
        if 绑定项 is None:
            raise 设备目录不可用错误('这条连接没有登记设备','device-hub/unbound')
        return 自身._在线帧(绑定项,信号)

    def 上报详情(自身, 对等, 详情, 信号=None):
        '把页面采集的展示字段叠到这条登录上'
        自身._断言可用()
        自身._取消检查(信号)
        绑定项=自身.对等表.get(对等)
        if 绑定项 is None:
            raise 设备目录不可用错误('这条连接没有登记设备','device-hub/unbound')
        if 绑定项.来源!='login' or (对等.交互 is not None and 对等.交互!='answer') or 绑定项.连接数==0:
            raise 设备目录不可用错误(
                '浏览器详情需要有在线流且能应答的登录连接','device-hub/browser-report-unavailable')
        页面=读上报(详情)
        if 页面 is None:
            raise 设备身份非法错误('浏览器展示字段不合法','device-hub/invalid-browser-report')
        绑定项.页面详情=合并详情(页面,绑定项.页面详情)
        自身._发布设备(绑定项.行.身份['id'])

    def 上报识别(自身, 对等, 来源, 证据, 信号=None):
        '把客户端证据交给当前识别来源核验，核验通过就认领这台设备'
        自身._断言可用()
        自身._取消检查(信号)
        绑定项=自身.对等表.get(对等)
        if 绑定项 is None:
            raise 设备目录不可用错误('这条连接没有登记设备','device-hub/unbound')
        策略=自身.识别
        if (策略 is None or 策略.来源!=来源 or 策略.核验 is None
                or 绑定项.识别来源 not in (None,策略.来源)):
            raise 设备目录不可用错误(
                '这个识别来源不接受这条连接的证据','device-hub/recognition-unavailable')
        if 绑定项.来源=='provider':
            return None
        键=策略.核验(对等,证据,信号)
        if 自身.识别 is not 策略 or 自身.对等表.get(对等) is not 绑定项:
            raise 设备目录不可用错误(
                '识别来源或连接绑定已经变了','device-hub/recognition-unavailable')
        自身._取消检查(信号)
        if 键 is not None:
            自身._认领(对等,绑定项,来源,键)
        return None

    def 登记识别(自身, 来源, 核验=None):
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

        def 认领(对等, 键):
            '把一条已核验的键报给目录'
            自身._断言可用()
            if 自身.识别 is not 策略:
                raise 设备目录不可用错误('这次识别登记已经结束','DEVICE_HUB_RECOGNITION_UNAVAILABLE')
            绑定项=自身.对等表.get(对等)
            if 绑定项 is None:
                raise 设备目录不可用错误('识别需要已绑定的连接','DEVICE_HUB_UNBOUND')
            自身._认领(对等,绑定项,来源,键)

        def 拆除句柄():
            '撤掉登记'
            拆除()
        return {'identify':认领,'dispose':拆除句柄}

    def _核验浏览器配置(自身, 对等, 证据, 信号):
        '内建的浏览器配置核验：证据必须是来源私有的 UUIDv4'
        自身._取消检查(信号)
        if not 是浏览器配置键(证据):
            raise 设备中心错误('浏览器配置键不合法','device-hub/invalid-profile')
        return 证据
