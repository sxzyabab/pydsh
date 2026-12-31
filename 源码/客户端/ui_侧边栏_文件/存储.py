from __future__ import annotations
lazy from .异常 import 文件树错误
lazy from ..ui_通用设置 import 会话列表变了

__all__=['文件树工具','文件树变了','会话列表变了']

文件树变了='sidebar-files/changed'#文件存储广播


class 文件树工具:
    '按标签取出文件树桶'

    @staticmethod
    def 分桶(状态:dict,标签标识:str)->dict:
        'start 之前没有桶。写者依赖这次播种'
        按标签=状态['byTab']
        if 标签标识 not in 按标签:
            raise 文件树错误('ui-sidebar-files: no tree for tab "'+str(标签标识)+'"')
        return 按标签[标签标识]
