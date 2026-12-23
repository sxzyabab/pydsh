'工具运行时的常量、并行上限解析、守卫层与执行器层登记'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ..作用域 import 匿名条目
from .异常 import 工具错误
from .执行 import 预执行允许,后执行接受
from .typescript类型 import ts类型渲染器
from .python类型 import python类型渲染器

__all__=[
    '默认最大并行调用','仅代码指令','sdk渲染器','呈现方式','工具常量工具',
    '守卫层','执行器层','审批请求',
]

默认最大并行调用=10#未显式配置时的并行上限
仅代码指令=(
    '`run_code` 是你唯一可以直接调用的工具 —— 点名任何其他工具的调用都会失败。'
    +'下面 SDK 声明的每个工具，都要从程序内部触达。'
)#PTC 呈现下模型可见的直呼规则
sdk渲染器={
    'typescript':ts类型渲染器.渲染工具sdk,
    'python':python类型渲染器.渲染工具sdkpy,
}#运行时语言 → SDK 渲染器
呈现方式=('native','ptc')#允许的工具呈现方式

class 工具常量工具:
    '工具运行时的常量读取与两条瀑布的内建决定'
    @staticmethod
    def 解析并行上限(原始上限:object)->int:
        '在配置边界解析并行上限：缺省十个，必须是正整数'
        上限=默认最大并行调用 if 原始上限 is None else 原始上限
        if isinstance(上限,bool) or not isinstance(上限,int) or 上限<1:
            raise 工具错误('maxParallelToolCalls 必须是正整数')
        return 上限

    @staticmethod
    def 默认允许(*_位置参数:object)->dict:
        'tools/pre-execute 瀑布的内建决定。瀑布会带载荷与最内层续体调进来，监听器按原键读回'
        return 预执行允许().转字典()

    @staticmethod
    def 默认接受(*_位置参数:object)->dict:
        'tools/post-execute 瀑布的内建决定。瀑布会带载荷与最内层续体调进来，监听器按原键读回'
        return 后执行接受().转字典()


class 守卫层:
    '一个作用域的在线守卫登记。作用域只用于与其他层共用建层签名'
    def __init__(自身,作用域:object):
        '建空表'
        自身.作用域=作用域
        自身.守卫=匿名条目()

    def __bool__(自身)->bool:
        '本层是否还有守卫'
        return bool(自身.守卫)

class 执行器层:
    '一个作用域的工具执行器登记。作用域只用于与其他层共用建层签名'
    def __init__(自身,作用域:object):
        '尚未设置执行器'
        自身.作用域=作用域
        自身.执行器=None

    def __bool__(自身)->bool:
        '本层是否已有执行器'
        return 自身.执行器 is not None

@数据类(frozen=True)
class 审批请求:
    '交给审批服务的一次工具批准请求。理由或展示理由缺席时组回的字典不含对应键'
    智能体:object
    工具名:str
    调用号:str
    理由:object=None
    展示理由:object=None

    def 转字典(自身)->dict:
        '审批服务按原键读取'
        结果={'agent':自身.智能体,'toolName':自身.工具名,'callId':自身.调用号}
        if 自身.理由 is not None:
            结果['reason']=自身.理由
        if 自身.展示理由 is not None:
            结果['displayReason']=自身.展示理由
        return 结果
