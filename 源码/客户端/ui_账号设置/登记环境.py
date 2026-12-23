'账号界面的共享闭包与状态'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from threading import Thread as 线程
from datetime import datetime
from urllib.parse import parse_qsl,urlencode,urlsplit,urlunsplit
from .上手引导凭据 import 登记补做
from ..ui_入口 import 发起页
from ..ui_入口 import 客户端版本
from .联系配置 import 联系字段
from .平台页 import 创建平台页
from .授权网址 import 授权网址带主题
from .浏览器登录 import 浏览器登录
from .账号头像装载 import 账号头像装载
from .赠金须知 import 创建赠金须知控制器
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_主题 import 主题运行时

__all__=['账号环境','建环境']

账号变了='account/changed'#账号快照变了，本模块 发布 广播
主题变了='theme/change'#主题服务广播
登录失效了='deepseek-account/session-expired'#账号控制器广播
要登录了='deepseek-account/model-sign-in-required'#账号控制器广播

class 账号环境:
    '登记期间共享的闭包与状态，建环境时逐项填入'


class 账号操作:
    '''账号域交给组件的服务对象。读是方法，写是方法，订阅走事实名。

    组件拿到的是这个对象，不再拿一袋读函数与订阅函数：宿主的快照只有这里
    一份，读方法返回它，变化由 发布 广播 账号变了。'''
    def __init__(自身,快照盒:dict,平台页通道:平台页通道,主题服务:主题运行时):
        '只记快照盒、平台页通道与主题服务，动作方法在建环境里逐个挂上'
        自身.快照盒=快照盒
        自身.平台页通道=平台页通道
        自身.主题服务=主题服务

    def 读账号(自身)->dict:
        '当前账号快照。两次变化之间是同一个对象'
        return 自身.快照盒['值']

    def 读平台页(自身)->dict|None:
        '当前平台页请求。没有请求时 None'
        return 自身.平台页通道.读页面()

    def 读主题(自身)->dict:
        '当前主题。主题服务自己持有，这里只转发'
        return 自身.主题服务.取主题()

    def 有运行任务(自身):
        '有没有还在用这个账号的任务。本树没有这个能力，恒抛'
        raise RuntimeError('本树没有 account.hasRunningAccountTasks')

def 建环境(上下文:上下文,配置值:dict|None=None)->账号环境:
    '建账号快照、控制器和副作用，并启动状态流'
    快照盒={'值':{
        'view':None,
        'details':None,
        'avatar':None,
        'failed':False,
        'loginVisible':False,
    }}
    def 发布(值:dict):
        '替换快照并广播'
        快照盒['值']=值
        上下文.广播(账号变了)
    def 取这一页()->object:
        '这条调用由哪一页发起，返回它的窗口。后台线程没有发起的页时抛'
        页面=发起页()
        if 页面 is None:
            raise RuntimeError('账号：此操作没有发起页面')
        return 页面.窗口
    def 是桌面页()->bool:
        '这一页有没有桌面桥'
        return getattr(取这一页(),'dshDesktop',None) is not None
    配置=联系字段({} if 配置值 is None else 配置值)
    def 目的地(网址:str)->str:
        '授权页带上当前色板'
        return 授权网址带主题(网址,上下文.theme.取主题()['active']['colorScheme'])
    浏览器=浏览器登录(目的地)
    def 拆浏览器()->可调用:
        '关掉还开着的授权标签'
        def 拆():
            '释放标签'
            浏览器.拆除()
        return 拆
    上下文.副作用(拆浏览器,'account: pending browser window')
    def 发布头像(值:dict|None):
        '把头像状态写进账号快照'
        发布({**快照盒['值'],'avatar':值})
    头像=账号头像装载(发布头像)
    def 拆头像()->可调用:
        '卸下头像加载'
        def 拆():
            '不再加载'
            头像.拆除()
        return 拆
    上下文.副作用(拆头像,'account: profile picture lifetime')
    def 客户()->dict:
        '一次账号调用的身份。调用时再读语言和时区'
        版本=客户端版本()
        if 版本 is None:
            raise RuntimeError('账号：此部署没有客户端版本')
        时刻=datetime.now().astimezone()
        return {
            'version':版本,
            'locale':'zh',
            'timezoneOffsetSeconds':int(时刻.utcoffset().total_seconds()),
        }
    def 发布须知(通知:dict|None):
        '没有通知时去掉字段。有通知时挂上'
        其余=dict(快照盒['值'])
        其余.pop('notice',None)
        if 通知 is None:
            发布(其余)
        else:
            其余['notice']=通知
            发布(其余)
    def 读赠金()->object:
        '读未通知的赠金。业务失败就抛'
        raise RuntimeError('本树没有 account.getUnnotifiedBonuses')
    def 确认赠金(账号标识:object,订单标识:object)->object:
        '把一笔订单标成已通知'
        raise RuntimeError('本树没有 account.ackBonusNotified')
    须知=创建赠金须知控制器({
        'ackRetryDelayMs':配置['bonusAckRetryDelayMs'],
        'ackRetryMaxDelayMs':配置['bonusAckRetryMaxDelayMs'],
        'read':读赠金,
        'acknowledge':确认赠金,
        'publish':发布须知,
    })
    def 拆须知()->可调用:
        '结束赠金生命周期'
        def 拆():
            '丢掉卡片和确认'
            须知['end']()
        return 拆
    上下文.副作用(拆须知,'account: bonus notice lifetime')
    #已登录才读资料和余额。状态流每一帧换掉 view，赠金须知跟登录态开关
    修订盒={'值':0}
    刷新中盒={'值':None}
    def 刷新():
        '已登录时读资料和余额。进行中的刷新不重复发'
        视图=快照盒['值'].get('view')
        if not isinstance(视图,dict) or 视图.get('status')!='credential-stored':
            return
        if 刷新中盒['值'] is not None:
            return
        代=修订盒['值']
        刷新中盒['值']=True
        def 写入(字段:str,值:object):
            '这一代还有效才写进 details'
            if 值 is None or 代!=修订盒['值']:
                return
            if isinstance(值,dict) and 值.get('status')=='failed':
                上下文.日志.警告('[deepseek-account] 账号读取失败：'+str(字段))
            细节=dict(快照盒['值'].get('details') or {})
            细节[字段]=值
            发布({**快照盒['值'],'details':细节})
        def 读栏(字段:str,查询:可调用):
            '查询失败记成 failed'
            try:
                值=查询()
            except Exception:
                值={'status':'failed'}
            写入(字段,值)
        def 读资料()->object:
            '资料成功且仍是这一代时开始加载头像'
            值=上下文.accountController.getProfile()
            if 代==修订盒['值'] and isinstance(值,dict) and 值.get('status')=='ready':
                人=值.get('value') if isinstance(值.get('value'),dict) else {}
                头像.设地址(人.get('avatarUrl'))
            return 值
        #资料和余额各记一栏。一栏失败记成 failed，不挡另一栏
        def 读余额()->object:
            '读充值余额和赠金'
            return 上下文.accountController.getBalance()
        读栏('profile',读资料)
        读栏('balance',读余额)
        if 刷新中盒['值']:
            刷新中盒['值']=None
    def 拆修订()->可调用:
        '卸下时作废在途的资料请求'
        def 拆():
            '抬高代际'
            修订盒['值']+=1
        return 拆
    上下文.副作用(拆修订,'account: details request lifetime')
    已拆除={'值':False}
    def 拆流()->可调用:
        '拆除状态流'
        def 拆():
            '标记已拆除'
            已拆除['值']=True
        return 拆
    上下文.副作用(拆流,'account: state stream')
    def 消费流():
        '把每一帧写进快照'
        try:
            for 视图 in 上下文.accountController.watch(None):
                修订盒['值']+=1
                刷新中盒['值']=None
                头像.重置()
                先前=快照盒['值']
                要初始化=isinstance(视图,dict) and 视图.get('status')=='credential-stored' and isinstance(视图.get('attempt'),dict) and 视图['attempt'].get('phase')=='succeeded' and not (isinstance(先前.get('view'),dict) and isinstance(先前['view'].get('attempt'),dict) and 先前['view']['attempt'].get('phase')=='succeeded')
                下一=dict(先前)
                旧须知=下一.pop('notice',None)
                下一['view']=视图
                下一['details']=None
                下一['avatar']=None
                下一['failed']=False
                if isinstance(视图,dict) and 视图.get('status')=='credential-stored' and 旧须知 is not None:
                    下一['notice']=旧须知
                发布(下一)
                浏览器.更新(视图)
                if isinstance(视图,dict) and 视图.get('status')=='credential-stored':
                    须知['begin']()
                else:
                    须知['end']()
                if 要初始化:
                    上下文.日志.警告('[deepseek-account] 这棵树上没有默认模型初始化')
                刷新()
        except Exception:
            if not 已拆除['值']:
                发布({**快照盒['值'],'failed':True})
    平台页通道=创建平台页(上下文)
    def 拆平台页()->可调用:
        '卸下平台页请求'
        def 拆():
            '丢掉请求，不通知业主'
            平台页通道.拆除()
        return 拆
    上下文.副作用(拆平台页,'account: platform page request')
    def 刷新账号():
        '重试头像，并重读余额和未通知赠金'
        头像.重试()
        刷新()
        须知['refresh']()
    def 打开平台页(再读:可调用)->可调用:
        '从充值页返回才重读。被换掉的页不读'
        def 打开(页:str,关闭时:可调用)->可调用:
            '打开一页，返回时按原因决定要不要重读'
            def 结束(原因:object):
                '先交给这一面，再按返回重读'
                关闭时(原因)
                if 原因=='returned' and 页=='top-up':
                    再读()
            return 平台页通道.打开(页,结束)
        return 打开
    def 头像失败(值:dict):
        '渲染出来的图片失败'
        头像.失败(值)
    过期序号=0
    要登录序号=0
    def 取过期序号()->int:
        '登录失效没有快照值，事件序号就是它的变化'
        return 过期序号
    def 取要登录序号()->int:
        '模型要求登录没有快照值，事件序号就是它的变化'
        return 要登录序号
    def 记登录失效(*_参数:object):
        '登录失效事件先记序号。界面随后按事实名刷新时读到的是新序号'
        nonlocal 过期序号
        过期序号=过期序号+1
    def 记要登录(*_参数:object):
        '要求登录事件先记序号。界面随后按事实名刷新时读到的是新序号'
        nonlocal 要登录序号
        要登录序号=要登录序号+1
    def 挂序号()->可调用:
        '两条事件各自加一。本监听的登记早于任何界面订阅，界面醒来时序号已涨'
        退订失效=上下文.监听(登录失效了,记登录失效)
        退订要登录=上下文.监听(要登录了,记要登录)
        def 拆():
            '卸下两条计数监听'
            退订要登录()
            退订失效()
        return 拆
    上下文.副作用(挂序号,'account: login event counters')
    def 意见反馈():
        '用这一次点击时的账号、版本和屏幕打开问卷'
        资料=None
        细节=快照盒['值'].get('details')
        if isinstance(细节,dict):
            资料=细节.get('profile')
        标识=None
        if isinstance(资料,dict) and 资料.get('status')=='ready' and isinstance(资料.get('value'),dict):
            标识=资料['value'].get('id')
        现场={
            'uid':标识,
            'version':客户端版本(),
            'width':取这一页().screen.width,
            'height':取这一页().screen.height,
            'pixelRatio':取这一页().devicePixelRatio,
        }
        def 打开问卷(设备信息:object):
            '拼问卷地址并打开'
            地址=urlsplit(配置['contactFormUrl'])
            比例=现场['pixelRatio']
            try:
                比例数=float(比例)
            except (TypeError,ValueError):
                比例数=1
            if 比例数!=比例数:
                比例数=1
            宽=round(现场['width']*比例数)
            高=round(现场['height']*比例数)
            设备=[设备信息]
            if 宽>0 and 高>0:
                设备.append('screen_resolution='+str(宽)+'x'+str(高))
            字段={
                'uid':现场['uid'],
                'source':配置['contactSource'],
                'harness_version':现场['version'],
                'device_info':'; '.join([项 for 项 in 设备 if 项]),
            }
            查询=parse_qsl(地址.query,keep_blank_values=True)
            表={}
            for 键,值 in 查询:
                表[键]=值
            for 名,值 in 字段.items():
                表['hide_'+名]='1'
                表.pop('prefill_'+名,None)
                if 值:
                    表['prefill_'+名]=值
            for 名 in ('os_version','device_brand','app_locale','screen_resolution','app_version','device_model'):
                表.pop('prefill_'+名,None)
                表.pop('hide_'+名,None)
            网址=urlunsplit((地址.scheme,地址.netloc,地址.path,urlencode(list(表.items())),地址.fragment))
            取这一页().open(网址,'_blank','noopener,noreferrer')
        #桌面桥给了设备信息就用它。没有或读取失败时仍打开问卷
        桌面桥=getattr(取这一页(),'dshDesktop',None)
        读设备=getattr(桌面桥,'deviceInfo',None) if 桌面桥 is not None else None
        if 读设备 is None:
            打开问卷(取这一页().navigator.userAgent)
            return
        def 已读(设备信息:object):
            '带上原生设备信息'
            打开问卷(设备信息 if isinstance(设备信息,str) else '')
        def 读失败(_错误:object=None):
            '原生信息可选，没有也打开问卷'
            打开问卷('')
        try:
            已读(读设备())
        except Exception as 错误:
            读失败(错误)
    def 显示登录(可见:object):
        '打开或关掉登录框'
        发布({**快照盒['值'],'loginVisible':可见})
    def 设引导(进行中:object):
        '引导占有登录框时推迟赠金卡片'
        发布({**快照盒['值'],'onboarding':进行中})
    def 赠金已展示(订单标识:object):
        '卡片画出一帧'
        须知['shown'](订单标识)
    def 赠金已关(订单标识:object):
        '用户关掉卡片'
        须知['dismiss'](订单标识)
    def 订账号(监听:可调用)->可调用:
        '账号快照变了就通知'
        def 变化(*_忽略:object):
            '广播不带载荷，转成无参回调'
            监听()
        return 上下文.监听(账号变了,变化)
    def 开始():
        '打开发起登录。失败写进快照再抛出'
        发布({**快照盒['值'],'loginVisible':True,'loginFailed':False})
        传输=getattr(取这一页(),'__DSH_TRANSPORT__',None)
        源=取这一页().location.origin
        if 是桌面页() and isinstance(传输,dict) and 传输.get('streamBaseUrl') is not None:
            源=取这一页().URL(传输['streamBaseUrl']).origin
        def 请求()->object:
            '向宿主发起登录'
            return 上下文.accountController.startSignIn(客户()['locale'],源,'desktop' if 是桌面页() else 'web')
        def 最新()->object:
            '发起返回前已经到达的视图'
            return 快照盒['值'].get('view')
        try:
            if 是桌面页():
                请求()
            else:
                浏览器.开始(请求,最新)
        except Exception as 错误:
            发布({**快照盒['值'],'loginFailed':True})
            raise 错误
    def 退出():
        '去掉本地账号凭证'
        上下文.accountController.signOut()
    操作=账号操作(快照盒,平台页通道,上下文.theme)
    操作.头像失败=头像失败
    操作.刷新账号=刷新账号
    操作.意见反馈=意见反馈
    操作.显示登录=显示登录
    操作.设引导=设引导
    操作.赠金已展示=赠金已展示
    操作.赠金已关=赠金已关
    操作.订账号=订账号
    操作.读过期序号=取过期序号
    操作.读要登录序号=取要登录序号
    操作.开始=开始
    操作.退出=退出
    def 注入操作(*位置参数:object)->dict:
        '槽位登记用的账号操作与主题'
        return {'账号操作':操作,'主题':上下文.theme}
    线=线程(target=消费流,daemon=True)
    线.start()
    环境=账号环境()
    环境.上下文=上下文
    环境.配置=配置
    环境.快照盒=快照盒
    环境.浏览器=浏览器
    环境.头像=头像
    环境.须知=须知
    环境.平台页通道=平台页通道
    环境.操作=操作
    环境.注入操作=注入操作
    环境.刷新=刷新
    环境.刷新账号=刷新账号
    环境.打开平台页=打开平台页
    环境.登记补做=登记补做
    环境.是桌面页=是桌面页
    环境.发布=发布
    return 环境
