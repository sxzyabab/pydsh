from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...配置.配置 import 页面策略
lazy from . import (
    异常,
    联系配置,
    覆盖层惰性,
    平台页,
    上手引导凭据,
    上手引导设置,
    格式化余额,
    上手引导余额,
    赠金须知,
    账号头像装载,
    浏览器登录,
    授权网址,
    上手引导状态,
    登出图标,
    登录对话框,
    登出对话框,
    账号头像,
    账号平台宿主,
    账号引导,
    账号分区,
    账号须知,
    账号菜单动作,
    账号菜单,
    账号配额须知,
    上手引导插图,
    上手引导欢迎步,
    上手引导额度步,
    上手引导目的步,
    上手引导过程步,
    上手引导确认,
    上手引导表面,
    平台覆盖层,
    桌面上手引导流程,
    桌面上手引导,
    桌面上手引导入口,
    登记界面,
    登记环境,
    静态资产,
    样式_账号头像,
    样式_登录对话框,
    样式_账号须知,
    样式_账号菜单,
    样式_账号分区,
    样式_上手引导表面,
    样式_平台覆盖层,
    样式_桌面上手引导,
)
lazy import time
lazy from threading import Thread as 线程
lazy from datetime import datetime
lazy from urllib.parse import parse_qsl,urlencode,urlsplit,urlunsplit
lazy from .联系配置 import 联系配置 as 联系配置模型
lazy from .上手引导设置 import 上手引导进度,上手引导进度工具
lazy from .联系配置 import 联系配置工具
lazy from .异常 import 账号设置错误
lazy from ..ui_入口 import 页面装备时执行
lazy from ..ui_入口 import 客户端版本
lazy from ..ui_入口 import 发起页
lazy from .平台页 import 平台页通道
lazy from .授权网址 import 授权网址工具
lazy from .浏览器登录 import 浏览器登录
lazy from .账号头像装载 import 账号头像装载
lazy from .赠金须知 import 赠金到期工具
lazy from ...工具.线程调度 import 线程调度器
lazy from .登记环境 import 账号环境,账号操作,账号变了,登录失效了,要登录了
lazy from .上手引导状态 import 桌面上手引导控制器
lazy from .桌面上手引导入口 import 桌面上手引导入口
lazy from .上手引导设置 import 桌面引导命名空间
lazy from .账号分区 import 账号分区
lazy from .账号平台宿主 import 账号平台宿主
lazy from .账号引导 import 账号引导
lazy from .账号菜单 import 账号菜单
lazy from .账号配额须知 import 账号配额须知
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_入口 import 页面

__all__=[
    '账号设置界面插件','配置','账号设置配置','异常','联系配置','覆盖层惰性','平台页','上手引导凭据',
    '上手引导设置','格式化余额','上手引导余额','赠金须知','账号头像装载',
    '浏览器登录','授权网址','上手引导状态','登出图标','登录对话框','登出对话框',
    '账号头像','账号平台宿主','账号引导','账号分区','账号须知','账号菜单动作',
    '账号菜单','账号配额须知','上手引导插图','上手引导欢迎步','上手引导额度步',
    '上手引导目的步','上手引导过程步','上手引导确认','上手引导表面','平台覆盖层',
    '桌面上手引导流程','桌面上手引导','桌面上手引导入口','登记环境',
]

def 配置(原始:object=None)->dict:
    '合并问卷选项和设备本地的上手引导进度，交出浏览器侧认的字典'
    结果=联系配置工具.联系字段({} if 原始 is None else 原始)
    结果.update(上手引导进度.model_validate({} if 原始 is None else 原始).model_dump(by_alias=True))
    return 结果


class 账号设置配置(BaseModel):
    '账号设置插件自己的配置：问卷选项与上手引导进度'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    联系:联系配置模型=Field(default_factory=联系配置模型,description='反馈问卷的地址与来源')
    引导:上手引导进度=Field(default_factory=上手引导进度,description='设备本地的上手引导进度')

    def 转字典(自身)->dict:
        '收成浏览器侧认的扁平字典：两套字段键不重叠，直接并起来'
        结果=自身.联系.model_dump(by_alias=True)
        结果.update(自身.引导.model_dump(by_alias=True))
        return 结果


class 账号设置界面插件:
    '把问卷选项交给网页壳，关掉设置自动呈现，并登记账号界面'
    依赖=['slots','accountController','theme','configForms']
    Config=账号设置配置

    def __init__(自身,上下文:上下文,配置值:账号设置配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值.转字典()
        if 客户端版本() is None:
            raise 账号设置错误('账号界面需要部署提供客户端版本（DSH_CLIENT_VERSION）')
        def 接线(子上下文:上下文):
            '有 settings 时关掉自动呈现'
            def 挂()->可调用:
                'auto:false 绑到本纤程'
                return 子上下文.settings.登记页面策略(页面策略(False),上下文.纤程)
            子上下文.副作用(挂)
        上下文.依赖启动(['settings'],接线)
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
        配置=联系配置工具.联系字段({} if 配置值 is None else 配置值)
        def 目的地(网址:str)->str:
            '授权页带上当前色板'
            return 授权网址工具.授权网址带主题(网址,上下文.theme.取主题()['active']['colorScheme'])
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
        选项={
            'ackRetryDelayMs':配置['bonusAckRetryDelayMs'],
            'ackRetryMaxDelayMs':配置['bonusAckRetryMaxDelayMs'],
            'read':读赠金,
            'acknowledge':确认赠金,
            'publish':发布须知,
        }
        范围盒={'当前':None}
        当前盒={'通知':None}
        读代盒={'值':0}
        定时盒={'值':None}
        确认中盒={'值':False}
        延迟盒={'值':选项['ackRetryDelayMs']}
        已报告=set()
        def 清定时():
            '清掉还没触发的确认'
            if 定时盒['值'] is not None:
                定时盒['值']()
                定时盒['值']=None
        def 设当前(通知:dict|None):
            '同一笔订单和消息不重复发布。换订单就清掉已报告'
            现在=当前盒['通知']
            if 通知 is None and 现在 is None:
                return
            新单=通知.get('orderId') if isinstance(通知,dict) else None
            旧单=现在.get('orderId') if isinstance(现在,dict) else None
            新文=通知.get('message') if isinstance(通知,dict) else None
            旧文=现在.get('message') if isinstance(现在,dict) else None
            新期=通知.get('expiresAt') if isinstance(通知,dict) else None
            旧期=现在.get('expiresAt') if isinstance(现在,dict) else None
            if 新单==旧单 and 新文==旧文 and 新期==旧期:
                return
            if 新单!=旧单:
                已报告.clear()
            当前盒['通知']=通知
            选项['publish'](通知)
        def 安排确认(延迟:int|float):
            '到点再确认队首'
            清定时()
            def 到时():
                '定时到了就跑确认'
                定时盒['值']=None
                跑确认()
            定时盒['值']=线程调度器.排期(max(1,延迟),到时)
        def 重置确认():
            '换账号或结束时丢掉上一轮确认'
            清定时()
            确认中盒['值']=False
            延迟盒['值']=选项['ackRetryDelayMs']
        def 开始确认():
            '有待确认的订单就立刻排一次'
            范围=范围盒['当前']
            if 范围 is not None and len(范围['pending'])>0:
                安排确认(0)
        def 应用(读时范围:dict,批:dict):
            '新订单换掉卡片。空批次只撤掉还没展示过的卡片'
            if 读时范围.get('accountId')!=批.get('accountId'):
                读时范围['accountId']=批.get('accountId')
                读时范围['pending'].clear()
                重置确认()
                设当前(None)
            候选=None
            赠金=批.get('bonuses') or []
            if len(赠金)>0:
                候选=赠金[0]
            if 候选 is None:
                现在=当前盒['通知']
                if 现在 is not None and 现在['orderId'] not in 已报告:
                    设当前(None)
                return
            现在=当前盒['通知']
            if isinstance(现在,dict) and 候选.get('orderId')==现在.get('orderId'):
                设当前({
                    'orderId':候选['orderId'],
                    'message':候选['message'],
                    'expiresAt':候选['expiresAt'],
                })
                return
            if 赠金到期工具.已过期(候选['expiresAt'],int(time.time()*1000)):
                return
            设当前({
                'orderId':候选['orderId'],
                'message':候选['message'],
                'expiresAt':候选['expiresAt'],
            })
        def 跑读取(读时范围:dict):
            '只采用最新一次读取。失败不改现有卡片'
            读代盒['值']+=1
            代=读代盒['值']
            批=None
            try:
                批=选项['read']()
            except Exception:
                批=None
            if 范围盒['当前'] is not 读时范围 or 代!=读代盒['值']:
                return
            if 批 is not None:
                应用(读时范围,批)
        def 跑确认():
            '一笔一笔确认。协议失败就退避重试，明确拒绝则这轮不再试'
            读时范围=范围盒['当前']
            if 读时范围 is None or 确认中盒['值']:
                return
            账号标识=读时范围.get('accountId')
            待确认=读时范围['pending']
            订单标识=待确认[0] if len(待确认)>0 else None
            if 账号标识 is None or 订单标识 is None:
                return
            确认中盒['值']=True
            def 仍拥有()->bool:
                '这次调用还是不是当时的账号'
                return 范围盒['当前'] is 读时范围 and 读时范围.get('accountId')==账号标识
            try:
                已确认=选项['acknowledge'](账号标识,订单标识)
            except Exception:
                if not 仍拥有():
                    return
                确认中盒['值']=False
                安排确认(延迟盒['值'])
                延迟盒['值']=min(延迟盒['值']*2,选项['ackRetryMaxDelayMs'])
                return
            if not 仍拥有():
                return
            确认中盒['值']=False
            if len(读时范围['pending'])>0 and 读时范围['pending'][0]==订单标识:
                读时范围['pending'].pop(0)
            延迟盒['值']=选项['ackRetryDelayMs']
            if 已确认 and len(读时范围['pending'])>0:
                安排确认(0)
            else:
                清定时()
        def 报告(订单标识:object):
            '展示过的订单放进确认队列'
            读时范围=范围盒['当前']
            现在=当前盒['通知']
            if 读时范围 is None or not isinstance(现在,dict) or 现在.get('orderId')!=订单标识 or 订单标识 in 已报告:
                return
            已报告.add(订单标识)
            if 订单标识 not in 读时范围['pending']:
                读时范围['pending'].append(订单标识)
            延迟盒['值']=选项['ackRetryDelayMs']
            安排确认(0)
        def 结束():
            '退出登录或卸下时丢掉卡片和确认'
            if 范围盒['当前'] is None:
                return
            重置确认()
            范围盒['当前']=None
            已报告.clear()
            设当前(None)
        def 开始须知():
            '同一轮登录再进入时保留卡片，并重新读一次'
            if 范围盒['当前'] is None:
                范围盒['当前']={'pending':[]}
            跑读取(范围盒['当前'])
        def 刷新须知():
            '设置页进入时再读一次。没有登录范围就直接结束'
            if 范围盒['当前'] is None:
                return
            开始确认()
            跑读取(范围盒['当前'])
        def 已展示(订单标识:object):
            '卡片画出一帧且还没过期才算展示'
            现在=当前盒['通知']
            if not isinstance(现在,dict) or 现在.get('orderId')!=订单标识:
                return
            if 赠金到期工具.已过期(现在['expiresAt'],int(time.time()*1000)):
                return
            报告(订单标识)
        def 关闭须知(订单标识:object):
            '用户关掉也算看过，先排队确认再撤下'
            现在=当前盒['通知']
            if not isinstance(现在,dict) or 现在.get('orderId')!=订单标识:
                return
            报告(订单标识)
            设当前(None)
        须知={
            'begin':开始须知,
            'end':结束,
            'refresh':刷新须知,
            'shown':已展示,
            'dismiss':关闭须知,
        }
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
        平台页通道实例=平台页通道(上下文)
        def 拆平台页()->可调用:
            '卸下平台页请求'
            def 拆():
                '丢掉请求，不通知业主'
                平台页通道实例.拆除()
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
                def 结束页(原因:object):
                    '先交给这一面，再按返回重读'
                    关闭时(原因)
                    if 原因=='returned' and 页=='top-up':
                        再读()
                return 平台页通道实例.打开(页,结束页)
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
        操作=账号操作(快照盒,平台页通道实例,上下文.theme)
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
        环境.平台页通道=平台页通道实例
        环境.操作=操作
        环境.注入操作=注入操作
        环境.刷新=刷新
        环境.刷新账号=刷新账号
        环境.打开平台页=打开平台页
        def 登记补做(函数:可调用):
            '登记界面把桌面和原生平台的登记交到这里。页面到了就立刻补做'
            上手引导凭据.补登记=函数
            if 上手引导凭据.已到页面 and 上手引导凭据.已补登记 is False:
                上手引导凭据.已补登记=True
                函数(上手引导凭据.最后一页.窗口)
        环境.登记补做=登记补做
        环境.是桌面页=是桌面页
        环境.发布=发布
        def 登记引导()->可调用:
            '模型设置里的账号登录'
            return 上下文.slots.register({
                'name':'settings.models.sign-in',
                'inject':环境.注入操作,
            },账号引导)
        上下文.slots.inject('settings.models.sign-in',登记引导)
        def 登记菜单()->可调用:
            '侧栏账号入口'
            return 上下文.slots.register({
                'name':'settings.launcher',
                'inject':环境.注入操作,
            },账号菜单)
        上下文.slots.inject('settings.launcher',登记菜单)
        def 注入分区()->可调用:
            '已登录才登记账号分区'
            退登={'值':None}
            def 更新(*_忽略:object):
                '登录状态变化时挂上或拆掉'
                视图=环境.快照盒['值'].get('view')
                if isinstance(视图,dict) and 视图.get('status')=='credential-stored':
                    if 退登['值'] is None:
                        def 标签()->str:
                            '分区名。用中文表原文，是账号与余额'
                            return '账号与余额'
                        退登['值']=上下文.slots.register({
                            'name':'settings.section',
                            'id':'account',
                            'order':-10,
                            'label':标签,
                            'inject':环境.注入操作,
                        },账号分区)
                else:
                    if 退登['值'] is not None:
                        退登['值']()
                        退登['值']=None
            退订阅=上下文.监听('account/changed',更新)
            更新()
            def 拆():
                '卸下监听和分区'
                退订阅()
                if 退登['值'] is not None:
                    退登['值']()
            return 拆
        上下文.slots.inject('settings.section',注入分区)
        def 选额度(业主:object)->dict|None:
            '只接账号额度这一种通知'
            #code 来自已落盘的回合错误，只有账号额度才进这条须知
            if isinstance(业主,dict) and 业主.get('code')=='ACCOUNT_QUOTA':
                return 业主
            return None
        def 登记额度()->可调用:
            '全帧额度通知'
            def 注入额度(会话标识:object=None,动作:object=None,窗口:object=None)->dict:
                '账号操作与平台页'
                注入={'账号操作':环境.操作}
                if 窗口 is not None and getattr(窗口,'dshPlatform',None) is not None:
                    注入['openPlatformPage']=环境.打开平台页(环境.刷新账号)
                return 注入
            return 上下文.slots.register({
                'name':'shell.quota-notice',
                'select':选额度,
                'inject':注入额度,
            },账号配额须知)
        上下文.slots.inject('shell.quota-notice',登记额度)
        def 补平台宿主(页:object):
            '这一页有原生平台桥时登记共享平台页'
            原生=getattr(页,'dshPlatform',None)
            if 原生 is None:
                return
            def 登记平台宿主()->可调用:
                '共享的原生平台页'
                def 注入宿主(*位置参数:object)->dict:
                    '账号操作与当前请求'
                    return {
                        '账号操作':环境.操作,
                        'closePage':环境.平台页通道.关闭,
                    }
                return 上下文.slots.register({
                    'name':'shell.overlay',
                    'id':'account.platform-page',
                    'inject':注入宿主,
                },账号平台宿主)
            上下文.slots.inject('shell.overlay',登记平台宿主)
        环境.补平台宿主=补平台宿主
        def 补桌面():
            '这一页有桌面桥时登记引导与凭据就绪'
            def 读上手引导密钥()->object:
                '读和原生登录同一份安全事实。没有桌面桥就失败'
                页=发起页()
                if 页 is None:
                    raise 账号设置错误('账号界面还没有发起的页面')
                桥=getattr(页.窗口,'dshOnboarding',None)
                if 桥 is None:
                    raise RuntimeError('桌面登录桥不可用')
                return 桥.hasApiKey()
            控制器=桌面上手引导控制器(
                上下文,
                上下文.configForms.get(桌面引导命名空间),
                上下文.configForms.get('ui-chat'),
                上下文.configForms.developerTools.setEnabled,
                操作.读账号,
                操作.订账号,
                读上手引导密钥,
            )
            def 拆引导()->可调用:
                '卸下引导控制器'
                def 拆():
                    '不再写进度'
                    控制器.拆除()
                return 拆
            上下文.副作用(拆引导,'account: desktop onboarding lifetime')
            #凭据、适配器和设置表单一变就作废已读密钥
            def 挂凭据()->可调用:
                '凭据或适配器变化时重查密钥'
                def 刷新凭据(_事件:object=None):
                    '忽略事件参数'
                    控制器.作废凭据()
                拆除器=[
                    上下文.监听('credentials/reference-updated',刷新凭据),
                    上下文.监听('llm/adapters-updated',刷新凭据),
                    上下文.configForms.订变化(刷新凭据),
                ]
                def 拆():
                    '卸下这三路'
                    for 退 in 拆除器:
                        退()
                return 拆
            上下文.副作用(挂凭据,'account: desktop credential readiness')
            def 登记桌面引导()->可调用:
                '登记壳层覆盖'
                def 注入引导(会话标识:object=None,动作:object=None,窗口:object=None)->dict:
                    '引导控制器、账号操作和动作'
                    注入={'控制器':控制器,'账号操作':操作}
                    def 设可见(可见:object):
                        '覆盖层是否还盖着工作区'
                        if 环境.快照盒['值'].get('desktopOnboardingVisible') is not 可见:
                            环境.发布({**环境.快照盒['值'],'desktopOnboardingVisible':可见})
                    注入['setVisible']=设可见
                    if 窗口 is not None and getattr(窗口,'dshPlatform',None) is not None:
                        注入['openPlatformPage']=环境.打开平台页(环境.刷新)
                    注入['update']=控制器.更新
                    注入['complete']=控制器.完成
                    注入['retry']=控制器.重试
                    return 注入
                return 上下文.slots.register({
                    'name':'shell.overlay',
                    'id':'desktop-onboarding',
                    'inject':注入引导,
                },桌面上手引导入口)
            上下文.slots.inject('shell.overlay',登记桌面引导)
        环境.补桌面=补桌面
        def 补页面登记(页:object):
            '页面已经挂上。桌面引导和原生平台页这时才登记'
            if getattr(页,'dshPlatform',None) is not None:
                操作.打开平台页=环境.打开平台页(环境.刷新账号)
                环境.补平台宿主(页)
            if getattr(页,'dshDesktop',None) is not None:
                补桌面()
        环境.登记补做(补页面登记)

        def 接页面(页面:页面):
            '页面挂上后补做账号侧的桌面与原生平台登记'
            if 页面 is None:
                raise 账号设置错误('账号界面没有页面')
            上手引导凭据.已到页面=True
            上手引导凭据.最后一页=页面
            if 上手引导凭据.补登记 is not None and 上手引导凭据.已补登记 is False:
                上手引导凭据.已补登记=True
                上手引导凭据.补登记(页面.窗口)

        def 订页面到达()->可调用:
            '页面到达时补做登记，插件卸载时退订'
            return 页面装备时执行(接页面)
        上下文.副作用(订页面到达,'ui-account: page arrival')

default=账号设置界面插件
