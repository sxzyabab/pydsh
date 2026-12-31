'创建和编辑共用的会话权限、分叉开关和端点档'
from __future__ import annotations
lazy from pywebbridge.元素 import div,p,span
lazy from ....客户端.ui_基础界面组件 import 分段控件
lazy from ....客户端.ui_基础界面组件 import 开关
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..分享选项 import 分享选项工具
lazy from ..查看者能力 import 会话模式
lazy from .ui_分享能力选择 import 分享能力选择
lazy from .样式_分享对话框 import 样式模块,所有样式

__all__=['表单行','行标签','提示段','分享权限字段']


class 表单行(div):
    '一行标签加控件或说明。权限、分叉与端点档共用'
    def __init__(自身,*子节点:object):
        '样式固定在元素里，调用处只给这一行的内容'
        super().__init__({'class':'row','data-dsh-css':样式模块},*子节点)


class 行标签(span):
    '行首的标签。三行和创建表单的到期行共用'
    def __init__(自身,文本:str):
        '只有文字不同'
        super().__init__({'class':'rowLabel','data-dsh-css':样式模块},文本)


class 提示段(p):
    '一行灰色说明。模式、分叉与端点档各一条'
    def __init__(自身,文本:str):
        '只有文字不同'
        super().__init__({'class':'hint','data-dsh-css':样式模块},文本)


class 分享权限字段(组件):
    '会话权限、分叉、端点档三行'
    __样式表__=所有样式
    需要页面能力=True

    def 子组件(自身)->tuple:
        '模式控件、分叉开关、端点开关与端点档都由渲染器安放'
        #读这一轮的模式、档和禁用
        属性=自身.属性
        译函数=属性.get('t')
        模式=属性.get('sessionMode')
        提供=属性.get('offered') or []
        层级=属性.get('tier') or 'none'
        禁用=属性.get('disabled') is True
        声明=[]

        #有会话权限才挂分段控件
        if 模式 is not None:
            声明.append(('模式',分段控件,{
                'id':属性.get('sessionModeControlId'),
                'label':分享选项工具.获取文案(译函数,'dialog.sessionMode'),
                'value':模式,
                'disabled':禁用,
                'options':[{'value':模式名,'label':分享选项工具.获取文案(译函数,'dialog.sessionMode.'+模式名)} for 模式名 in 会话模式],
                'onChange':属性.get('onSessionMode'),
            }))

        #分叉和端点开关始终挂上
        声明.append(('分叉',开关,{
            'checked':属性.get('allowsFork') is True,
            'disabled':禁用,
            'label':分享选项工具.获取文案(译函数,'dialog.allowsFork'),
            'onChange':属性.get('onAllowsFork'),
        }))
        声明.append(('端点',开关,{
            'checked':层级!='none',
            'disabled':禁用 or len(提供)==0,
            'label':分享选项工具.获取文案(译函数,'dialog.capabilities'),
            'onChange':自身.改端点,
        }))

        #有提供端点才挂档位
        if len(提供)>0:
            声明.append(('能力',分享能力选择,{
                'offered':提供,'tier':层级,'stale':属性.get('stale') is True,
                'disabled':禁用,'controlId':属性.get('capabilityControlId'),
                'onPick':属性.get('onTier'),'t':译函数,
            }))
        return tuple(声明)

    def 改端点(自身,是否开启:object):
        '端点档总开关。打开时能读就用 read，否则用 write'
        改=自身.属性.get('onTier')
        if not callable(改):
            return
        if 是否开启 is not True:
            改('none')
            return
        有读=False
        for 能力组 in 自身.属性.get('offered') or []:
            if len(能力组.get('readable') or [])>0:
                有读=True
        改('read' if 有读 else 'write')

    def 渲染(自身)->object:
        '三行：会话权限、分叉、端点档，加各自的说明'
        #会话权限这一行
        属性=自身.属性
        译函数=属性.get('t')
        模式=属性.get('sessionMode')
        不支持=属性.get('modeUnsupported') is True
        提供=属性.get('offered') or []
        模式文=分享选项工具.获取文案(译函数,'dialog.sessionMode')
        模式子=[行标签(模式文)]
        if 模式 is None:
            模式子.append(span({'class':'testWarn','data-dsh-css':样式模块},
                分享选项工具.获取文案(译函数,'dialog.permissions.modeUnsupported')))
        else:
            模式坑=自身.取坑('模式')
            if 模式坑 is not None:
                模式子.append(模式坑)
        子节点=[表单行(*模式子)]
        if 不支持 is not True and 模式 is not None:
            子节点.append(提示段(分享选项工具.获取文案(译函数,'dialog.sessionMode.hint.'+模式)))

        #分叉这一行
        叉子=[行标签(分享选项工具.获取文案(译函数,'dialog.allowsFork'))]
        分叉坑=自身.取坑('分叉')
        if 分叉坑 is not None:
            叉子.append(分叉坑)
        子节点.append(表单行(*叉子))
        子节点.append(提示段(分享选项工具.获取文案(译函数,'dialog.allowsForkHint')))

        #端点档这一行
        端子=[行标签(分享选项工具.获取文案(译函数,'dialog.capabilities'))]
        端点坑=自身.取坑('端点')
        if 端点坑 is not None:
            端子.append(端点坑)
        子节点.append(表单行(*端子))
        if len(提供)==0:
            子节点.append(提示段(分享选项工具.获取文案(译函数,'dialog.capabilities.empty')))
        else:
            能力坑=自身.取坑('能力')
            if 能力坑 is not None:
                子节点.append(能力坑)
        return div({'data-dsh-css':样式模块,'class':'permissions'},*子节点)
