'已存分享的权限区：权限值、到期说明、链接说明和保存反馈'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from datetime import datetime,timezone
lazy from pywebbridge.元素 import div,fieldset,legend,p,span
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..分享选项 import 分享选项工具
lazy from .ui_分享权限字段 import 分享权限字段,表单行,行标签
lazy from .样式_分享对话框 import 样式模块,所有样式

__all__=['分享编辑面板']


class 说明段(p):
    '链接区里的一行灰色说明'
    def __init__(自身,文本:str):
        '只有文字不同'
        super().__init__({'class':'description','data-dsh-css':样式模块},文本)


class 分享编辑面板(组件):
    '有分享之后才显示的权限区'
    __样式表__=所有样式
    需要页面能力=True

    def 子组件(自身)->tuple:
        '权限字段由渲染器安放，份额每次刷新重算'
        编辑=自身.属性.get('edit')
        if 编辑 is None:
            return ()
        译函数=自身.属性.get('t')
        return (('权限',分享权限字段,{
            't':译函数,
            'sessionMode':编辑.分享模式(),'allowsFork':编辑.分享分叉(),
            'offered':编辑.提供,'tier':编辑.层级(),'stale':编辑.过期选择(),
            'disabled':编辑.保存中,'sessionModeControlId':编辑.模式控件标识,
            'capabilityControlId':编辑.能力控件标识,
            'onSessionMode':编辑.挑模式,'onAllowsFork':编辑.挑分叉,'onTier':编辑.挑层级,
        }),)

    def 造链接子(自身,译函数:可调用|object,编辑:object)->list:
        '链接说明区。访问方式或译文变了就换说明'
        不可用文=分享选项工具.获取文案(译函数,'dialog.accessUnavailable')
        if 编辑.访问 is None:
            return [说明段(不可用文)]
        访问=编辑.访问
        文案键='dialog.mode.selected' if 访问.get('mode')=='selected' else 'dialog.mode.open'
        子节点=[说明段(分享选项工具.获取文案(译函数,文案键))]
        if 访问.get('mode')=='selected':
            子节点.append(说明段(
                分享选项工具.获取文案(译函数,'dialog.selectedCount',{'count':访问.get('selectedCount')})))
            子节点.append(p({
                'class':'testWarn','data-dsh-css':样式模块,
            },分享选项工具.获取文案(译函数,'dialog.selectedRetired')))
        if 访问.get('deploymentCount',0)>0:
            子节点.append(p({
                'class':'testWarn','data-dsh-css':样式模块,
            },分享选项工具.获取文案(译函数,'dialog.deploymentAccess',{'count':访问.get('deploymentCount')})))
        return 子节点

    def 渲染(自身)->object:
        '标题、权限字段、到期行、链接区与保存反馈'
        #还不能显示就留空坑
        属性=自身.属性
        编辑=属性.get('edit')
        权限坑=自身.取坑('权限')
        if 属性.get('visible') is not True or 编辑 is None or 权限坑 is None:
            return fieldset({'data-dsh-css':样式模块,'class':'capabilities'})

        #有截止时间才给清除
        译函数=属性.get('t')
        if 编辑.存下到期 is None:
            到期文=分享选项工具.获取文案(译函数,'dialog.expiry.never')
        else:
            try:
                到期时刻=datetime.fromisoformat(编辑.存下到期.replace('Z','+00:00'))
            except ValueError:
                到期日文=编辑.存下到期
            else:
                if 到期时刻.tzinfo is None:
                    到期时刻=到期时刻.replace(tzinfo=timezone.utc)
                到期日文=到期时刻.astimezone(timezone.utc).date().isoformat()
            到期文=分享选项工具.获取文案(译函数,'dialog.expiry.until',{'time':到期日文})
        到期行子=[
            行标签(分享选项工具.获取文案(译函数,'dialog.expiry')),
            span({'class':'description','data-dsh-css':样式模块},到期文),
        ]
        if 编辑.存下到期 is not None:
            到期行子.append(按钮(
                变体='ghost',
                尺寸='sm',
                禁用=编辑.保存中,
                按下=编辑.清除到期,
                子节点=分享选项工具.获取文案(译函数,'dialog.expiry.clear')))

        #标题、权限、到期和链接说明
        子节点=[
            legend({'class':'label','data-dsh-css':样式模块},
                分享选项工具.获取文案(译函数,'dialog.permissions')),
            权限坑,
            表单行(*到期行子),
            div({'class':'field','data-dsh-css':样式模块},
                span({'class':'label','data-dsh-css':样式模块},
                    分享选项工具.获取文案(译函数,'dialog.linkSharing')),
                *自身.造链接子(译函数,编辑)),
        ]

        #保存成功或失败
        if 编辑.保存提示!='':
            子节点.append(span({
                'class':'testOk','data-dsh-css':样式模块,
            },编辑.保存提示))
        if 编辑.保存错误!='':
            子节点.append(span({
                'class':'testFail','data-dsh-css':样式模块,'role':'alert',
            },编辑.保存错误))
        return fieldset({'data-dsh-css':样式模块,'class':'capabilities'},*子节点)
