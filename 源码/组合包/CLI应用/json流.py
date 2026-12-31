'`--json` 运行投影：从一只智能体的耐久会话事件导出有界有序事件流'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...基础设施.通用工具 import 截断utf8字节 as 截断utf8#按码点边界截断
lazy from ...模型后端.llm import 助手流工具
__all__=['最大字符串字节','最大事件字节','约束json工具']

最大字符串字节=8*1024#每串与每键默认上限
#单事件序列化上限含换行；终局 final 豁免
最大事件字节=32*1024
行终止字节=1#换行占用
最大深度=64

@数据类(eq=False)
class 截断旗:
    '约束字符串时原地抬起的截断旗。写出的线协议键仍是 truncated'
    已截断:bool=False

@数据类(eq=False)
class 非有限标记:
    '扫 JSON 数值时原地记下的非有限数'
    有非有限:bool=False

@数据类(frozen=True)
class 步用量:
    '一步里累加中的提供者用量，以及各次尝试是否都带了用量'
    用量:object
    完整:bool

@数据类(frozen=True)
class 投影选项:
    '投影的工作目录与单串字节上限。没给就用调用处默认'
    工作目录:object=None
    最大串字节:object=None

@数据类(frozen=True)
class 投影句柄:
    '一次 JSON 投影的收场与拆除'
    收场:object
    拆除:object

class 编码行工具:
    '按线协议锁死的 JSON 序列化'

    @staticmethod
    def 编码行(值:object)->str:
        '按线协议锁死的 JSON 序列化'
        return 紧凑json编码(值)


class 约束json工具:
    '约束并序列化一条投影载荷'

    @staticmethod
    def 约束json行(事件:dict,最大串字节:int=最大字符串字节,最大事件字节数:int=最大事件字节)->str:
        '在串上限与整行上限下序列化一条投影载荷，不含尾换行'
        def 约束值(值:object,最大字节:int,状态:截断旗,深度:int=0)->object:
            '递归约束可 JSON 序列化值里的每个字符串，含键'
            if isinstance(值,str):
                if len(值.encode('utf-8'))<=最大字节:
                    return 值
                状态.已截断=True
                return 截断utf8(值,最大字节)
            #容器超过深度上限就整支换成截断标记
            if isinstance(值,list):
                if 深度>=最大深度:
                    状态.已截断=True
                    return '[truncated: depth]'
                return [约束值(元素,最大字节,状态,深度+1) for 元素 in 值]
            if isinstance(值,dict):
                if 深度>=最大深度:
                    状态.已截断=True
                    return '[truncated: depth]'
                约束后={}
                for 键,元素 in 值.items():
                    if len(键.encode('utf-8'))<=最大字节:
                        约束键=键
                    else:
                        状态.已截断=True
                        约束键=截断utf8(键,最大字节)
                    约束后[约束键]=约束值(元素,最大字节,状态,深度+1)
                return 约束后
            return 值

        状态=截断旗()
        约束后=约束值(事件,最大串字节,状态)
        if 状态.已截断:
            约束后['truncated']=True
        #行上限先扣掉结尾换行
        限额=最大事件字节数-行终止字节
        整行=编码行工具.编码行(约束后)
        if len(整行.encode('utf-8'))<=限额:
            return 整行
        #整行仍超限时只留标量；再超就只留 type
        标量={}
        for 键,值 in 约束后.items():
            if 值 is None or not isinstance(值,(dict,list)):
                标量[键]=值
        标量['truncated']=True
        短行=编码行工具.编码行(标量)
        if len(短行.encode('utf-8'))<=限额:
            return 短行
        return 编码行工具.编码行({'type':约束后['type'] if 'type' in 约束后 else None,'truncated':True})


class 流用量工具:
    '从助手流取出提供者用量'

    @staticmethod
    def 流用量(流:object)->object:
        '一次尝试流里提供者报告的用量'
        用量块=助手流工具.末条助手流块(流,'usage')
        if 用量块 is None:
            return None
        return 用量块['usage'] if 'usage' in 用量块 else None


class 用量累加工具:
    '跨尝试累加一步用量'

    @staticmethod
    def 相加可选(甲:object,乙:object)->object:
        '两边都有才求和'
        if 甲 is None or 乙 is None:
            return None
        return 甲+乙

    @staticmethod
    def 累加用量(状态:步用量,下一次:object)->步用量:
        '跨尝试累加一步用量；任一次缺样本则整步省略'
        if 下一次 is None:
            return 步用量(状态.用量,False)
        if 状态.用量 is None:
            return 步用量(下一次,状态.完整)
        #输入输出必加；总量、缓存和推理任一侧缺了就整项省略
        总计=状态.用量
        总量=用量累加工具.相加可选(总计['totalTokens'] if 'totalTokens' in 总计 else None,下一次['totalTokens'] if 'totalTokens' in 下一次 else None)
        缓存读=用量累加工具.相加可选(总计['cacheReadTokens'] if 'cacheReadTokens' in 总计 else None,下一次['cacheReadTokens'] if 'cacheReadTokens' in 下一次 else None)
        缓存写=用量累加工具.相加可选(总计['cacheWriteTokens'] if 'cacheWriteTokens' in 总计 else None,下一次['cacheWriteTokens'] if 'cacheWriteTokens' in 下一次 else None)
        推理=用量累加工具.相加可选(总计['reasoningTokens'] if 'reasoningTokens' in 总计 else None,下一次['reasoningTokens'] if 'reasoningTokens' in 下一次 else None)
        用量={
            'inputTokens':总计['inputTokens']+下一次['inputTokens'],
            'outputTokens':总计['outputTokens']+下一次['outputTokens'],
        }
        if 总量 is not None:
            用量['totalTokens']=总量
        if 缓存读 is not None:
            用量['cacheReadTokens']=缓存读
        if 缓存写 is not None:
            用量['cacheWriteTokens']=缓存写
        if 推理 is not None:
            用量['reasoningTokens']=推理
        return 步用量(用量,状态.完整)


