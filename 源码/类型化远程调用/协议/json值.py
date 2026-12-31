'远程载体共用的无损 JSON 检查'
from __future__ import annotations
lazy import math

__all__=['远程json工具']

class 远程json工具:
    '判断一个值能否原样通过远程载体，不强制转换、不省略'
    @staticmethod
    def 是否远程json值(值:object)->bool:
        '值能否在 JSON 传输上不强制转换、不省略'
        return 远程json工具.走访(值,set())

    @staticmethod
    def 是否远程上行项(值:object)->bool:
        '值可否作为一条上行项：无损 JSON，或顶层 None（对应 TS undefined）'
        return 值 is None or 远程json工具.是否远程json值(值)

    @staticmethod
    def 走访(值:object,祖先:set)->bool:
        '按容器身份防环，逐层检查'
        #标量只收 None、字符串、布尔、整数和有限浮点
        if 值 is None or isinstance(值,str) or isinstance(值,bool):
            return True
        if isinstance(值,float):
            return math.isfinite(值)
        if isinstance(值,int) and not isinstance(值,bool):
            return True
        #列表用身份防环，元素必须同样能无损传输
        if type(值) is list:
            身份=id(值)
            if 身份 in 祖先:
                return False
            祖先.add(身份)
            try:
                for 项 in 值:
                    if not 远程json工具.走访(项,祖先):
                        return False
                return True
            finally:
                祖先.discard(身份)
        #只有普通 dict；键须为字符串，值再走一遍
        if type(值) is not dict:
            return False
        身份=id(值)
        if 身份 in 祖先:
            return False
        祖先.add(身份)
        try:
            for 键 in 值:
                if not isinstance(键,str):
                    return False
                if not 远程json工具.走访(值[键],祖先):
                    return False
            return True
        finally:
            祖先.discard(身份)

