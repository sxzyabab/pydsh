'与求值器所有权和持久化无关的原生应用程序对象，以及本包的异常'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类

__all__=[
    '应用程序句柄','快照标识','观察汇聚端','观察选项','辅助功能选项','原生运行配置','应用程序许可',
    '参数错误','协议错误',
]

应用程序句柄=str#辅助进程发出的应用程序选择
快照标识=str#辅助进程发出的辅助功能观察身份


class 参数错误(Exception):
    '模型操作没通过准入'

    def __init__(自身,消息:str):
        '记下给调用方看的说明'
        super().__init__(消息)
        自身.name='Error'#与普通 Error 同一身份
        自身.message=消息


class 协议错误(Exception):
    '原生结果没通过校验'

    def __init__(自身,消息:str):
        '记下说明'
        super().__init__(消息)
        自身.message=消息


class 观察汇聚端:
    '调用方拥有的可选输出。持久化与图像准入在外部'

    def __init__(自身,text:可调用,image:可调用):
        '记下文本和图像两个发出函数'
        自身._text=text
        自身._image=image

    def text(自身,文本值:str)->object:
        '发出观察到的应用程序状态文本'
        return 自身._text(文本值)

    def image(自身,截图:dict)->object:
        '发出已校验的编码图像'
        return 自身._image(截图)


class 观察选项:
    '观察默认发出。返回值不受此选项影响'

    def __init__(自身,emit:bool=True):
        '缺省发出'
        自身.emit=emit#为假则只返回、不发给汇聚端


class 辅助功能选项(观察选项):
    '完整观察请求的内容。每次读取替换该表面的索引'

    def __init__(自身,emit:bool=True,disableDiffing:bool|None=None,includeMenus:bool|None=None,details:bool|None=None):
        '菜单默认折叠，细节默认省略'
        super().__init__(emit)#发出开关
        自身.disableDiffing=disableDiffing#保留的兼容选项，观察从不是差分
        自身.includeMenus=includeMenus
        自身.details=details#标识、全局点边界和完整动作名


@数据类(frozen=True)
class 原生运行配置:
    '交给平台通道的握手与限额。线路键只在转字典里出现'
    辅助路径:str
    工作目录:str
    超时毫秒:int
    辅助功能超时毫秒:int
    连接超时毫秒:int
    截图超时毫秒:int
    最大请求字节:int
    最大响应字节:int
    宽限毫秒:int
    文本事件间隔毫秒:float

    def 转字典(自身)->dict:
        '写成握手与客户端仍在用的线路字段'
        return {
            'helperPath':自身.辅助路径,
            'cwd':自身.工作目录,
            'timeoutMs':自身.超时毫秒,
            'axTimeoutMs':自身.辅助功能超时毫秒,
            'connectTimeoutMs':自身.连接超时毫秒,
            'screenshotTimeoutMs':自身.截图超时毫秒,
            'maxRequestBytes':自身.最大请求字节,
            'maxResponseBytes':自身.最大响应字节,
            'graceMs':自身.宽限毫秒,
            'textEventIntervalMs':自身.文本事件间隔毫秒,
        }


@数据类(frozen=True)
class 应用程序许可:
    '一条已保存的应用程序许可'
    标识:str
    名称:str
    可执行路径:str

    @classmethod
    def 从原始(类,数据:dict)->应用程序许可:
        '从配置或设置里的一条许可字典读出'
        return 类(数据['id'],数据['name'],数据['executablePath'])

    def 转字典(自身)->dict:
        '写回 allowedApps 条目'
        return {'id':自身.标识,'name':自身.名称,'executablePath':自身.可执行路径}
