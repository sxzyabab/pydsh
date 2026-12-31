'用户编辑在进会话状态之前先校验。键名保持上游英文'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .校验任务 import 任务校验工具
lazy from .校验批注 import 目标校验工具
lazy from .记录 import 检查点字节,记录工具
lazy from ..异常 import 记录无效
lazy from ....工具.值 import 字段要求工具
lazy from ..策略.策略 import 输出语言表

__all__=['编辑请求工具','导入请求','移除请求','控制请求','送达请求','讨论请求','优先级请求']


@数据类(frozen=True)
class 导入请求:
    '把检查点文本导入当前会话'
    会话标识: str
    标识: str
    内容: str
    复制: bool
    继续: bool
    动作='import'


@数据类(frozen=True)
class 移除请求:
    '从当前计划移除一棵树'
    会话标识: str
    树: str
    草稿: object
    动作='remove'


@数据类(frozen=True)
class 控制请求:
    '保存一条暂停或继续请求'
    会话标识: str
    目标: object
    标识: str
    意图: str
    文本: str
    动作='control'


@数据类(frozen=True)
class 送达请求:
    '把 sending 收成 accepted 或 unknown'
    会话标识: str
    标识: str
    送达: str
    动作='delivery'


@数据类(frozen=True)
class 讨论请求:
    '给树、任务或报告写讨论'
    会话标识: str
    目标: object
    标识: str
    文本: str
    动作='annotate'


@数据类(frozen=True)
class 优先级请求:
    '改一条任务的优先级'
    会话标识: str
    树: str
    任务: str
    优先级: object
    动作='priority'


class 编辑请求工具:
    '用户编辑请求的判别联合解析'
    @staticmethod
    def 校验浏览器语言(值:object)->str:
        '只接受时间线能输出的语言标识'
        if 值 not in 输出语言表:
            raise 记录无效('界面语言不在时间线输出语言里')
        return 值

    @staticmethod
    def 解析(值:object)->导入请求 |移除请求 |控制请求 |送达请求 |讨论请求 |优先级请求:
        '用户动作。导入和移除会进维护，其余直接写记录'
        if not isinstance(值,dict) or 'action' not in 值:
            raise 记录无效('编辑请求缺少 action')
        动作=值['action']
        if 动作=='import':
            return 编辑请求工具.解析导入(值)
        if 动作=='remove':
            return 编辑请求工具.解析移除(值)
        if 动作=='control':
            return 编辑请求工具.解析控制(值)
        if 动作=='delivery':
            return 编辑请求工具.解析送达(值)
        if 动作=='annotate':
            return 编辑请求工具.解析讨论(值)
        if 动作=='priority':
            return 编辑请求工具.解析优先级(值)
        raise 记录无效('未知的编辑动作')

    @staticmethod
    def 校验会话(值:dict)->str:
        '会话标识 1 到 256 字'
        标识=值.get('sessionId')
        if not isinstance(标识,str) or len(标识)<1 or len(标识)>256:
            raise 记录无效('会话标识长度不合法')
        return 标识

    @staticmethod
    def 只许(值:dict,键表:tuple):
        '请求键必须都在允许表里'
        for 键 in 值:
            if 键 not in 键表:
                raise 记录无效('编辑请求有未知字段')

    @staticmethod
    def 解析导入(值:dict)->导入请求:
        '导入检查点。copy 和 continue 缺省为否'
        编辑请求工具.只许(值,('action','sessionId','id','content','copy','continue'))
        内容=值.get('content')
        if not isinstance(内容,str) or len(内容.encode('utf-8'))>检查点字节:
            raise 记录无效('导入内容超出大小')
        标识=值.get('id')
        if not isinstance(标识,str) or len(标识)<1 or len(标识)>128:
            raise 记录无效('导入标识长度不合法')
        复制=值['copy'] if 'copy' in 值 else False
        继续=值['continue'] if 'continue' in 值 else False
        if 复制 is not True and 复制 is not False:
            raise 记录无效('copy 必须是布尔')
        if 继续 is not True and 继续 is not False:
            raise 记录无效('continue 必须是布尔')
        return 导入请求(
            编辑请求工具.校验会话(值),标识,内容,复制,继续)

    @staticmethod
    def 解析移除(值:dict)->移除请求:
        '移除一棵树。draft 可选'
        编辑请求工具.只许(值,('action','sessionId','tree','draft'))
        草稿=None
        if 'draft' in 值:
            if 值['draft'] is not True and 值['draft'] is not False:
                raise 记录无效('draft 必须是布尔')
            草稿=值['draft']
        return 移除请求(
            编辑请求工具.校验会话(值),任务校验工具.校验树标识(值.get('tree')),草稿)

    @staticmethod
    def 解析控制(值:dict)->控制请求:
        '暂停或继续'
        编辑请求工具.只许(值,('action','sessionId','target','id','intent','text'))
        意图=值.get('intent')
        if 意图!='pause' and 意图!='resume':
            raise 记录无效('控制意图不合法')
        return 控制请求(
            编辑请求工具.校验会话(值),
            目标校验工具.从控制字典(值.get('target')),
            任务校验工具.校验笔记标识(值.get('id')),
            意图,
            字段要求工具.是去空白文本(1,4000)(值.get('text')),
        )

    @staticmethod
    def 解析送达(值:dict)->送达请求:
        '把 sending 收成 accepted 或 unknown'
        编辑请求工具.只许(值,('action','sessionId','id','delivery'))
        送达=值.get('delivery')
        if 送达!='accepted' and 送达!='unknown':
            raise 记录无效('送达只能是 accepted 或 unknown')
        return 送达请求(
            编辑请求工具.校验会话(值),任务校验工具.校验笔记标识(值.get('id')),送达)

    @staticmethod
    def 解析讨论(值:dict)->讨论请求:
        '给树、任务或报告写讨论'
        编辑请求工具.只许(值,('action','sessionId','target','id','text'))
        return 讨论请求(
            编辑请求工具.校验会话(值),
            目标校验工具.从讨论字典(值.get('target')),
            任务校验工具.校验笔记标识(值.get('id')),
            字段要求工具.是去空白文本(1,4000)(值.get('text')),
        )

    @staticmethod
    def 解析优先级(值:dict)->优先级请求:
        '改一条任务的优先级'
        编辑请求工具.只许(值,('action','sessionId','tree','task','priority'))
        return 优先级请求(
            编辑请求工具.校验会话(值),
            任务校验工具.校验树标识(值.get('tree')),
            任务校验工具.校验任务标识(值.get('task')),
            任务校验工具.校验优先级(值.get('priority')),
        )
