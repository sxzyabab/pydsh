'创建分享：会话权限、分叉、端点档，以及一次创建'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import fieldset,legend,span
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..分享选项 import 分享选项工具
lazy from ..所有者分享 import 所有者分享工具
lazy from ..所有者.所有者身份 import 可以创建分享
lazy from .ui_分享能力选择 import 层级选择
lazy from .ui_分享权限字段 import 分享权限字段,表单行,行标签
lazy from ..查看者能力 import 读会话模式
lazy from .样式_分享对话框 import 样式模块,所有样式

__all__=['分享创建状态','分享创建表单']


class 分享创建状态:
    '创建表单的值和那一次创建'
    def __init__(自身,取选项:可调用):
        '选项每次创建时再取，避免用开对话框时的旧检查'
        自身.取选项=取选项
        自身.忙碌=False
        自身.正在创建=False
        自身.能力层级='none'
        自身.会话模式='view'
        自身.允许分叉=False
        自身.模式结果=None
        自身.会话模式控件标识='liveshare-create-mode-'+str(id(自身))
        自身.能力控件标识='liveshare-create-cap-'+str(id(自身))
        自身.变更=None

    def 选项(自身)->dict:
        '当前这一轮的输入'
        return 自身.取选项() if callable(自身.取选项) else {}

    def 通知(自身):
        '值变了就刷新'
        if callable(自身.变更):
            自身.变更()

    def 设会话模式(自身,模式:str):
        '记下要创建的会话权限'
        自身.会话模式=模式
        自身.通知()

    def 设允许分叉(自身,开关:object):
        '分叉开关跟档位无关'
        自身.允许分叉=开关 is True
        自身.通知()

    def 设能力层级(自身,层级:str):
        '记下端点档'
        自身.能力层级=层级
        自身.通知()

    def 正在创建中(自身)->bool:
        '关闭对话框时要知道创建还在不在飞'
        return 自身.正在创建

    def 创建(自身):
        '先确认连通和发布权限，再创建，端点另写一次'
        #已经在创建就停
        if 自身.正在创建:
            return

        #没登录就报身份那一行
        选项=自身.选项()
        译函数=选项.get('t')
        报错=选项.get('onError')
        身份=选项.get('ownerIdentity')
        if 可以创建分享(身份) is not True:
            说明=选项.get('identityStateLine')
            if callable(报错):
                报错(说明() if callable(说明) else '')
            return
        自身.正在创建=True
        自身.忙碌=True
        if callable(报错):
            报错('')
        自身.通知()

        #连通和发布权限没过就停
        try:
            连通=选项.get('connectivity')
            测连通=选项.get('testConnectivity')
            if 连通!='ok':
                if not callable(测连通) or 测连通() is not True:
                    return
            权限=选项.get('permission')
            测权限=选项.get('testPermission')
            if 权限!='ok' and 权限!='warn':
                if not callable(测权限) or 测权限() is not True:
                    return

            #创建这一份分享
            创建结果=所有者分享工具.调用分享(选项.get('shares'),'create',{
                'sessionId':选项.get('sessionId'),
                'sessionTitle':选项.get('sessionTitle'),
                'sessionMode':自身.会话模式,
                'allowsFork':自身.允许分叉,
            })
            成功,数据,_=所有者分享工具.读远程(创建结果)
            if 成功 is not True:
                if callable(报错):
                    报错(分享选项工具.获取文案(译函数,'dialog.hostUnavailable'))
                return
            报出=读会话模式(所有者分享工具.字段(数据,'sessionMode'))
            自身.模式结果='granted' if 报出==自身.会话模式 else 'notGranted'

            #端点另写。失败不撤回已创建的分享
            提供=选项.get('offered') or []
            if len(提供)>0 and 自身.能力层级!='none':
                try:
                    端点=所有者分享工具.调用分享(选项.get('shares'),'setCapabilities',{
                        'shareId':所有者分享工具.字段(数据,'shareId'),
                        'capabilities':层级选择(提供,自身.能力层级),
                    })
                    端点好,_,_=所有者分享工具.读远程(端点)
                    if 端点好 is not True and callable(报错):
                        报错(分享选项工具.获取文案(译函数,'dialog.capabilities.createFailed'))
                except Exception:
                    if callable(报错):
                        报错(分享选项工具.获取文案(译函数,'dialog.capabilities.createFailed'))

            #创建回答交给调用方
            采纳=选项.get('onCreated')
            if callable(采纳):
                采纳(数据,{
                    'reportedMode':报出,
                    'requestedMode':自身.会话模式,
                    'allowsFork':自身.允许分叉,
                })
        except Exception:
            if callable(报错):
                报错(分享选项工具.获取文案(译函数,'dialog.hostUnavailable'))
        finally:
            自身.正在创建=False
            自身.忙碌=False
            自身.通知()


class 分享创建表单(组件):
    '还没有分享时的权限字段和到期说明'
    __样式表__=所有样式
    需要页面能力=True

    def 子组件(自身)->tuple:
        '权限字段由渲染器安放，份额每次刷新重算'
        表单=自身.属性.get('form')
        if 表单 is None:
            return ()
        译函数=自身.属性.get('t')
        return (('权限',分享权限字段,{
            't':译函数,
            'sessionMode':表单.会话模式,'allowsFork':表单.允许分叉,
            'offered':表单.选项().get('offered') or [],'tier':表单.能力层级,
            'disabled':自身.属性.get('disabled') is True or 表单.忙碌 is True,
            'sessionModeControlId':表单.会话模式控件标识,
            'capabilityControlId':表单.能力控件标识,
            'onSessionMode':表单.设会话模式,'onAllowsFork':表单.设允许分叉,
            'onTier':表单.设能力层级,
        }),)

    def 渲染(自身)->object:
        '标题、权限字段和永不到期那一行'
        表单=自身.属性.get('form')
        权限坑=自身.取坑('权限')
        if 表单 is None or 权限坑 is None:
            return fieldset({'data-dsh-css':样式模块,'class':'capabilities'})
        译函数=自身.属性.get('t')
        return fieldset({'data-dsh-css':样式模块,'class':'capabilities'},
            legend({'data-dsh-css':样式模块,'class':'label'},
                分享选项工具.获取文案(译函数,'dialog.permissions')),
            权限坑,
            表单行(
                行标签(分享选项工具.获取文案(译函数,'dialog.expiry')),
                span({'class':'description','data-dsh-css':样式模块},
                    分享选项工具.获取文案(译函数,'dialog.expiry.never')),
            ),
        )
