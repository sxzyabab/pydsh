'把表面附件的结构启发式换成发给所路由模型的图片和文件表示'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类

lazy from ..异常 import 计量错误
lazy from .计价 import 计价工具

__all__=['公开表面节点','已计价表面']


@数据类(frozen=True)
class 公开表面节点:
    '测量结果里的一个表面节点。序号、令牌、启发式令牌只在交出测量时组回'
    序号:int
    令牌:int
    启发式令牌:int


@数据类(frozen=True)
class 已计价表面:
    '按路由计价后的公开节点与合计'
    节点:tuple
    表面令牌:int

    @classmethod
    def 从节点列表(类,节点列表:tuple,定价:dict|None=None,文件文本:可调用|None=None)->已计价表面:
        '按模型请求的附件投影为一有序表面定价。价格条数必须与图片出现次数一致'
        #没有可用的图片定价、也没有文件正文时，公开价就用启发式
        图片列表=[] if 定价 is None else [图片 for 节点 in 节点列表 for 图片 in 节点.图片]
        有文件=文件文本 is not None and any(len(节点.文件)>0 for 节点 in 节点列表)
        if (定价 is None or len(图片列表)==0) and not 有文件:
            表面令牌=0
            公开=[]
            for 节点 in 节点列表:
                表面令牌+=节点.启发式令牌
                公开.append(公开表面节点(节点.序号,节点.启发式令牌,节点.启发式令牌))
            return 类(tuple(公开),表面令牌)
        价格列表=[] if 定价 is None else 定价['priceImages'](图片列表)
        if 定价 is not None and len(价格列表)!=len(图片列表):
            raise 计量错误(
                f'token 计量：路由图片定价返回 {len(价格列表)} 个价格，但出现了 {len(图片列表)} 次'
            )
        #文件改按正文计价，图片改按视觉令牌加说明文字
        游标=0
        表面令牌=0
        公开=[]
        for 节点 in 节点列表:
            令牌数=节点.启发式令牌
            if 文件文本 is not None and len(节点.文件)>0:
                令牌数-=节点.文件结构令牌
                for 文件 in 节点.文件:
                    令牌数+=计价工具.内容([{'type':'text','text':文件文本(文件)}])
            if 定价 is not None and len(节点.图片)>0:
                令牌数-=节点.图片结构令牌
                for _出现 in 节点.图片:
                    价格=价格列表[游标]
                    游标+=1
                    令牌数+=价格['visualTokens']+计价工具.内容([{'type':'text','text':价格['text']}])
            表面令牌+=令牌数
            公开.append(公开表面节点(节点.序号,令牌数,节点.启发式令牌))
        return 类(tuple(公开),表面令牌)
