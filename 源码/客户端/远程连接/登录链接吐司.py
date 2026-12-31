'剪贴板结果吐司，设置关掉后仍显示'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 具名图标
lazy from .远程连接控制器 import 变化事件

__all__=['登录链接吐司']


class 登录链接吐司(组件):
    '成功或失败各一则'
    __样式表__=()
    __监听事件__=(变化事件,)#复制结果与序号都在这条事件上换
    必需份额=('链接控制器',)

    def 子组件(自身)->tuple:
        '有提示才有那一条吐司。序号进标识，新提示就是新的一条'
        快照=自身.属性['链接控制器'].读快照()
        提示=快照.提示
        if 提示 is None:
            return ()
        if 提示=='linkCopied':
            份额={'text':'链接已复制'}
        else:
            份额={'text':'无法复制登录链接，请检查剪贴板权限后重试'}
        if 提示=='linkCopied':
            份额['tone']='success'
        else:
            份额['icon']=具名图标.警告16()
        return (('条'+str(快照.序号),吐司,份额),)

    def 渲染(自身)->object:
        '吐司的坑就是根；没有提示时交一个不占布局的空壳'
        快照=自身.属性['链接控制器'].读快照()
        if 快照.提示 is None:
            return div({'style':'display:contents'})
        坑=自身.取坑('条'+str(快照.序号))
        if 坑 is None:
            return div({'style':'display:contents'})
        return 坑
