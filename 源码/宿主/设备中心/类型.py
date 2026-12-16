'目录行的公开形状。宿主写这些字典，界面照着读，键名就是上游线路字段名'
__all__=['造状态','造设备行','造列表','来源_网关','来源_准入','来源保留名']

来源_网关='dsh/gateway'#宿主自己的网关在线状态
来源_准入='dsh/admission'#审批与占位状态
来源保留名=(来源_网关,来源_准入)#插件不许用这两个来源名


def 造状态(来源,状态,流标识=None):
    '一条在线状态。流标识只给插件登记的在线流'
    行={'source':来源,'status':状态}
    if 流标识 is not None:
        行['streamId']=流标识
    return 行


def 造设备行(标识,种类,安全,状态,型号=None,平台=None,平台版本=None,
        浏览器=None,最近登录毫秒=None,属性表=None):
    '目录里的一行。状态总在，属性表为空时整键不出现'
    行={'id':标识,'kind':种类,'secure':安全,'states':list(状态)}
    if 型号 is not None:
        行['model']=型号
    if 平台 is not None:
        行['platform']=平台
    if 平台版本 is not None:
        行['platformVersion']=平台版本
    if 浏览器 is not None:
        行['browser']=dict(浏览器)
    if 最近登录毫秒 is not None:
        行['lastLoginAt']=最近登录毫秒
    if 属性表:
        行['attributes']=dict(属性表)
    return 行


def 造列表(主机标识,当前设备标识,设备,轮询毫秒):
    '所有者可见的整份目录'
    return {
        'hostId':主机标识,
        'currentDeviceId':当前设备标识,
        'devices':list(设备),
        'pollIntervalMs':轮询毫秒,
    }
