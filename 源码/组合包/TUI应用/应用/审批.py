'''审批。把工具审批请求接到收件箱，由界面作答'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ..绘制.宽度 import 宽度工具
from ..模型.浮层栈 import 浮层协议
from ..模型.块 import 工具参数工具
from ..组件.浮层框 import 浮层框工具
if 仅类型检查:
    from ..绘制.画布 import 画布
    from ..绘制.区域 import 区域
    from ..模型.收件箱 import 收件箱,条目
    from ..平台.按键 import 按键
    from 内核.会话 import 会话

__all__=['审批台','审批浮层']

回看条数=200

class 审批台:
    '把审批请求转进收件箱并阻塞'
    def __init__(自身,箱:收件箱,标题查询:可调用):
        '记下收件箱与标题查询'
        自身.箱=箱
        自身.标题查询=标题查询

    @staticmethod
    def 参数摘要(会话:会话|None,调用号:object)->str:
        '按调用号从会话日志里取工具摘要。找不到给空串'
        if 会话 is None or 调用号 is None:
            return ''
        for 事件 in reversed(会话.snapshotEvents(max(0,会话.seq-回看条数),会话.seq)):
            if 事件.类型!='tool/call':
                continue
            数据=事件.数据 or {}
            if 数据.get('callId')==调用号:
                return 工具参数工具.摘要(str(数据.get('name') or ''),数据.get('arguments'))
        return ''

    def 登记(自身,请求:dict)->str:
        '登记并阻塞，只交回服务认的两个词'
        智能体=请求['agent']
        会话号=智能体.session.id
        摘要=审批台.参数摘要(智能体.session,请求.get('callId'))
        结果=自身.箱.等审批(会话号,自身.标题查询(会话号),
            请求['toolName'],摘要,请求.get('reason'))
        return 'allowed-once' if 结果=='allowed-once' else 'rejected'

class 审批浮层(浮层协议):
    '一条待决审批。默认焦点在拒绝'
    def __init__(自身,项:条目,箱:收件箱):
        '记下待决与收件箱'
        super().__init__('审批','需要批准')
        自身.项=项
        自身.箱=箱

    def 画(自身,画布:画布,屏:区域):
        '工具名、参数、理由、等待时长与键位'
        框,内=浮层框工具.画框(画布,屏,自身.标题,min(屏.高度,18),min(屏.宽度-2,78))
        行=内.顶边
        画布.写文本(行,内.左边,宽度工具.切到宽度('工具 '+自身.项.工具名,内.宽度)[0],('粗体',))
        行+=1
        if 自身.项.参数!='':
            for 段 in 宽度工具.折到宽度('参数 '+自身.项.参数,内.宽度):
                if 行>=内.顶边+内.高度-2:
                    break
                画布.写文本(行,内.左边,段,('次要',))
                行+=1
        if 自身.项.理由:
            for 段 in 宽度工具.折到宽度(f'理由 {自身.项.理由}',内.宽度):
                if 行>=内.顶边+内.高度-2:
                    break
                画布.写文本(行,内.左边,段,('警告',))
                行+=1
        浮层框工具.画提示(画布,框,内,
            f'已等 {int(自身.项.等了())} 秒 · y 允许一次 · n 或回车拒绝')

    def 处理(自身,键:按键)->str:
        '超时闭合后自己退出；y 允许，n 或回车拒绝，Esc 拒绝'
        if 自身.项.已解决:
            自身.关闭()
            return '关闭'
        if 键.种类=='字符' and 键.字符.lower() in ('y','1'):
            自身.箱.作答(自身.项.序号,'allowed-once')
            自身.关闭()
            return '关闭'
        if 键.种类 in ('esc','回车') or (键.种类=='字符' and 键.字符.lower() in ('n','2')):
            自身.箱.作答(自身.项.序号,'rejected')
            自身.关闭()
            return '关闭'
        return '继续'
