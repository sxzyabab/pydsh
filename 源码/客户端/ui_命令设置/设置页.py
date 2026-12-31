'终端设置页：摘要一行说明，其余视图画共享设置表单'
from __future__ import annotations
lazy from ..ui_基础界面组件 import 取值字段
lazy from ..ui_基础界面组件 import 插件设置页

__all__=['终端设置']


class 终端设置(插件设置页):
    '终端执行器的设置页：命令超时与单流输出上限'
    必需份额=('view','表单','edit','resetField','discard','save')

    def 摘要句(自身)->str:
        '摘要视图那一句说明'
        return '限制每条命令最多能跑多久、最多输出多少内容。'

    def 声明字段(自身,状态:dict)->tuple:
        '表单视图里的两个数字字段'

        def 改超时(文:str):
            '把失焦后的超时草稿交给暂存'
            自身.属性['edit']('timeoutMs',文)

        def 复超时()->str:
            '恢复超时默认，返回该写回输入框的文本'
            return 自身.属性['resetField']('timeoutMs')

        def 改上限(文:str):
            '把失焦后的输出上限交给暂存'
            自身.属性['edit']('maxOutputBytes',文)

        def 复上限()->str:
            '恢复输出上限默认，返回该写回输入框的文本'
            return 自身.属性['resetField']('maxOutputBytes')
        超时=状态['timeoutMs']
        上限=状态['maxOutputBytes']
        return (
            ('超时',取值字段,{
                '标识':'plugin-config-shell-timeout',
                '标题':'命令超时（毫秒）',
                '提示':'单条命令允许运行多久，超时即终止。',
                '非法说明':'请填数字；留空表示使用默认值。',
                '数字':True,
                '禁用':not 状态['writable'],
                '文本':超时['text'],
                '已覆盖':超时['overridden'],
                '非法':超时['invalid'],
                '编辑回调':改超时,
                '复位回调':复超时,
            }),
            ('上限',取值字段,{
                '标识':'plugin-config-shell-output',
                '标题':'单流输出上限（字节）',
                '提示':'超出部分会转存到临时文件，而不是被丢弃。',
                '非法说明':'请填数字；留空表示使用默认值。',
                '数字':True,
                '禁用':not 状态['writable'],
                '文本':上限['text'],
                '已覆盖':上限['overridden'],
                '非法':上限['invalid'],
                '编辑回调':改上限,
                '复位回调':复上限,
            }),
        )
