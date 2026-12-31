'声明形状校验：一份预设的子插件列表必须是什么样'
from __future__ import annotations
__all__=['插件行校验工具']

class 插件行校验工具:
    '校验一份预设的子插件列表形状，含嵌套组'

    @staticmethod
    def 查找插件行问题(行列表:object,位置:str='')->str|None:
        '校验已解析的插件行列表，含嵌套组。合法返回 None，否则返回第一条问题的说明'
        if not isinstance(行列表,list):
            if 位置=='':
                return '组合体必须是插件行的顶层列表'
            return '组 '+位置+' 必须容纳插件行列表'
        for 下标 in range(len(行列表)):
            标注='第 '+str(下标+1)+' 行' if 位置=='' else 位置+' 第 '+str(下标+1)+' 行'
            行=行列表[下标]
            if not isinstance(行,dict):
                return 标注+' 不是插件行（需要带 name 的映射）'
            名称=行['name'] if 'name' in 行 else None
            if not isinstance(名称,str) or 名称=='':
                return 标注+' 未给出插件名（需要非空 name 字符串）'
            if 'group' in 行 and 行['group'] is True:
                嵌套=插件行校验工具.查找插件行问题(行['config'] if 'config' in 行 else None,标注)
                if 嵌套 is not None:
                    return 嵌套
        return None
