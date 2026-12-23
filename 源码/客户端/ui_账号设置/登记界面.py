'账号界面登记入口'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from .登记环境 import 建环境,账号环境
from .上手引导状态 import 桌面上手引导控制器
from .桌面上手引导入口 import 桌面上手引导入口
from .上手引导凭据 import 读上手引导密钥
from .上手引导设置 import 桌面引导命名空间
from .账号分区 import 账号分区
from .账号平台宿主 import 账号平台宿主
from .账号引导 import 账号引导
from .账号菜单 import 账号菜单
from .账号配额须知 import 账号配额须知
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['登记界面']

def 登记设置入口(环境:账号环境):
    '登记模型设置、侧栏菜单与账号分区'
    上下文=环境.上下文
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

def 登记额度与平台(环境:账号环境):
    '登记额度通知与共享原生平台页'
    上下文=环境.上下文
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

def 登记桌面(环境:账号环境):
    '登记桌面上手引导、原生平台页补做与页面回调'
    #有桌面桥才登记引导。凭据或适配器一变就重查密钥
    上下文=环境.上下文
    操作=环境.操作
    def 补桌面():
        '这一页有桌面桥时登记引导与凭据就绪'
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

def 登记界面(上下文:上下文,配置值:dict|None=None):
    '在桌面和普通网页里登记账号界面，并跟上账号状态流。问卷选项用插件配置，不读页面全局'
    环境=建环境(上下文,配置值)
    登记设置入口(环境)
    登记额度与平台(环境)
    登记桌面(环境)
