'设置里的会话日志上传开关，以及关掉设置后仍在的保存提示'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div
lazy from ..ui_基础界面组件 import 开关标记
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_设置 import 设置解析值变了,设置文档变了,设置命名空间变了
lazy from .上传偏好 import 写入变了
lazy from .样式_上传行 import 样式模块,所有样式

__all__=['上传行','上传提示','样式模块','所有样式']

标题='在使用官方模型 API 时上传会话日志'


@数据类(frozen=True)
class 上传行规格:
    '这一行要显示的东西：已接受的开关状态、是否禁用、写入函数'
    选中:bool
    禁用:bool
    写入:可调用


class 上传行工具:
    '会话日志上传行的份额读取'

    @staticmethod
    def 读上传行规格(属性:dict)->上传行规格:
        '''份额里的配置表单与写入偏好只在这里读一次。

        配置表单 交出宿主设置描述，状态字 loading、ready、unavailable 是线协议
        值，只有 ready 且可写时才放开开关。
        写入偏好 交出写入进度，busy 为真时也禁用。
        '''
        上传=属性['配置表单'].读描述()
        值=上传['value']
        选中=False
        if 值 is not None and 'enabled' in 值:#宿主没写过这个字段时就是关
            选中=值['enabled'] is True
        禁用=属性['写入偏好'].读快照()['busy'] is True
        if 上传['status']!='ready' or 上传['writable'] is not True:
            禁用=True
        return 上传行规格(选中=选中,禁用=禁用,写入=属性['setEnabled'])


class 上传行(组件):
    '设置里的会话日志上传开关'
    __样式表__=所有样式
    必需份额=('配置表单','写入偏好','setEnabled')
    __监听事件__=(设置解析值变了,设置文档变了,设置命名空间变了,写入变了)

    def 渲染(自身)->object:
        '左边标题与说明，右边开关。开关带的是这一轮的选中态'
        规格=上传行工具.读上传行规格(自身.属性)
        return div({'class':'row','data-dsh-css':样式模块},
            div({},
                div({'class':'title','data-dsh-css':样式模块},标题),
                div({'class':'description','data-dsh-css':样式模块},
                    '帮助改进 DeepSeek 模型与产品'),
            ),
            开关标记(
                选中=规格.选中,
                禁用=规格.禁用,
                标签=标题,
                变更=规格.写入,
            ),
        )


class 上传提示(组件):
    '设置关掉后仍显示保存结果。吐司由渲染器按序号整条换'
    必需份额=('写入偏好',)
    __监听事件__=(写入变了,)

    def 子组件(自身)->tuple:
        '有提示时报一条吐司。序号进标识，新提示就是新的一条'
        状态=自身.属性['写入偏好'].读快照()
        提示=状态['notice']
        if 提示 is None:
            return ()
        if 提示=='saved':#notice 只有 saved 与 failed 两种
            文字='设置已保存'
            语气='success'
        else:
            文字='无法保存设置'
            语气=None
        吐司属性={'text':文字}
        if 语气 is not None:
            吐司属性['tone']=语气
        标识='上传提示吐司'+str(状态['sequence'])
        return ((标识,吐司,吐司属性),)

    def 渲染(自身)->object:
        '吐司的坑就是根；没有提示时交一个不占布局的空壳'
        状态=自身.属性['写入偏好'].读快照()
        if 状态['notice'] is None:
            return div({'style':'display:contents'})
        坑=自身.取坑('上传提示吐司'+str(状态['sequence']))
        if 坑 is None:
            return div({'style':'display:contents'})
        return 坑
