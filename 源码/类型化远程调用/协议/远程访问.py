'远程访问控制的资源。global 没有身份，其它种类各有一个线上标识。资源之间互不蕴含'
from __future__ import annotations
远程访问资源种类=('global',)#内建种类。声明的种类在运行时并入

__all__=['远程访问资源种类','远程访问资源工具']

class 远程访问资源工具:
    '拼与识别交给访问策略的资源。资源是远程载荷，键名就是线协议名'
    @staticmethod
    def 是全局资源(资源:object)->bool:
        '是不是内建的全局资源。带 id 的不算'
        if not isinstance(资源,dict) or 资源.get('kind')!='global':
            return False
        return 'id' not in 资源

    @staticmethod
    def 资源于(种类:str,标识:object=None)->dict:
        '按种类拼一条资源。global 不带标识'
        if 种类=='global':
            return {'kind':'global'}
        return {'kind':种类,'id':标识}

