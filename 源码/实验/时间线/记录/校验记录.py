'会话日志里的时间线记录信封。字典跨过会话投影，按线路读写'
from __future__ import annotations
lazy from ....工具.值 import 解析数据类,字段,任意json,未出现,数值,字段要求工具
lazy from ..异常 import 记录无效
lazy from .记录 import 记录工具
lazy from .校验任务 import 任务校验工具,任务树,任务回执
lazy from .校验批注 import 批注校验工具,批注
lazy from .校验报告 import 报告校验工具,报告

__all__=[
    '记录校验工具',
]

送达表=('accepted','unknown')


class 记录校验工具:
    '插件记录信封的入口校验。字段判定全在声明里，这里只做拆装'
    @staticmethod
    def 是标记真(值:object)->object:
        '只能是 true'
        if 值 is not True:
            raise ValueError('只能是 true')
        return 值

    @staticmethod
    def 校验导入续作(值:object)->dict:
        '经用户收件箱送出的导入续作'
        return 导入续作.解析(值).转字典()

    @staticmethod
    def 校验树记录(值:object)->dict:
        '一次已保存的任务树更新'
        return 树记录.解析(值).转字典()

    @staticmethod
    def 校验导入记录(值:object)->dict:
        '导入的树和它的讨论'
        return 导入记录.解析(值).转字典()

    @staticmethod
    def 校验导入就绪(值:object)->dict:
        '整份导入已经写入耐久存储后的标记'
        return 导入就绪.解析(值).转字典()

    @staticmethod
    def 校验移除记录(值:object)->dict:
        '从当前计划拿掉一棵树'
        return 移除记录.解析(值).转字典()

    @staticmethod
    def 校验选择记录(值:object)->dict:
        '选中一棵已保存的树'
        return 选择记录.解析(值).转字典()

    @staticmethod
    def 校验批注记录(值:object)->dict:
        '用户写下的讨论或控制请求'
        return 批注记录.解析(值).转字典()

    @staticmethod
    def 校验回复记录(值:object)->dict:
        '模型对一条讨论的回复'
        return 回复记录.解析(值).转字典()

    @staticmethod
    def 校验送达记录(值:object)->dict:
        '控制请求有没有被收下'
        return 送达记录.解析(值).转字典()

    @staticmethod
    def 校验优先级记录(值:object)->dict:
        '用户改过的优先级'
        return 优先级记录.解析(值).转字典()

    @staticmethod
    def 校验报告记录(值:object)->dict:
        '一份已校验的区间报告'
        return 报告记录.解析(值).转字典()

    @staticmethod
    def 校验失败记录(值:object)->dict:
        '一次失败的区间报告'
        return 失败记录.解析(值).转字典()

    @staticmethod
    def 校验请求记录(值:object)->dict:
        '报告请求，以及它复用的会话前缀长度'
        return 请求记录.解析(值).转字典()


@解析数据类(错误=记录无效)
class 导入续作:
    '经用户收件箱送出的导入续作'
    标识:str=字段(键名='id',校验=字段要求工具.是笔记标识)
    文本:str=字段(键名='text',最小长度=1)


@解析数据类(错误=记录无效)
class 树记录:
    '一次已保存的任务树更新'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    调用标识:str=字段(键名='callId',最小长度=1)
    树:任务树=字段(键名='tree')
    回执:任务回执|None|未出现=字段(键名='receipt')


@解析数据类(错误=记录无效)
class 导入记录(树记录):
    '导入的树和它的讨论'
    批注表:tuple[批注,...]=字段(键名='annotations')
    已预备:bool|未出现=字段(键名='prepared',校验=记录校验工具.是标记真)
    续作:导入续作|未出现=字段(键名='continuation')


@解析数据类(错误=记录无效)
class 导入就绪:
    '整份导入已经写入耐久存储后的标记'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    调用标识:str=字段(键名='callId',最小长度=1)


@解析数据类(错误=记录无效)
class 移除记录:
    '从当前计划拿掉一棵树'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    树:str=字段(键名='treeId',校验=字段要求工具.是标识)


@解析数据类(错误=记录无效)
class 选择记录:
    '选中一棵已保存的树'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    调用标识:str=字段(键名='callId',最小长度=1)
    树:str=字段(键名='treeId',校验=字段要求工具.是标识)


@解析数据类(错误=记录无效)
class 批注记录:
    '用户写下的讨论或控制请求'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    批注项:批注=字段(键名='annotation')


@解析数据类(错误=记录无效)
class 回复记录:
    '模型对一条讨论的回复'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    标识:str=字段(键名='id',校验=字段要求工具.是笔记标识)
    文本:str=字段(键名='text',最小长度=1,最大长度=4000,首尾无空白=True)
    创建时刻:数值=字段(键名='createdAt',最小值=0)


@解析数据类(错误=记录无效)
class 送达记录:
    '控制请求有没有被收下。sending 不能写进这条记录'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    标识:str=字段(键名='id',校验=字段要求工具.是笔记标识)
    送达:str=字段(键名='delivery',校验=字段要求工具.是枚举(送达表))


@解析数据类(错误=记录无效)
class 优先级记录:
    '用户改过的优先级'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    树:str=字段(键名='treeId',校验=字段要求工具.是标识)
    任务:str=字段(键名='taskId',校验=字段要求工具.是标识)
    优先级:str|None=字段(键名='priority')
    创建时刻:数值=字段(键名='createdAt',最小值=0)


@解析数据类(错误=记录无效)
class 报告记录:
    '一份已校验的区间报告'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    报告:报告=字段(键名='report')


@解析数据类(错误=记录无效)
class 失败记录:
    '一次失败的区间报告'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    标识:str=字段(键名='id',校验=字段要求工具.是标识)
    消息:str=字段(键名='message',最小长度=1)


@解析数据类(错误=记录无效)
class 请求记录:
    '报告请求，以及它复用的会话前缀长度'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    会话:str=字段(键名='sessionId',最小长度=1)
    标识:str=字段(键名='id',校验=字段要求工具.是标识)
    上下文序号:int=字段(键名='contextSeq',最小值=0)
    前缀长度:int=字段(键名='prefixLength',最小值=0)
    请求:任意json|None
