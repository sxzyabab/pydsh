from __future__ import annotations
lazy from ...基础设施.通用工具 import 紧凑json编码

__all__=['渲染资源结果']

class 资源渲染工具:
    '资源结果里的二进制载荷替换'
    @staticmethod
    def 替换二进制(节点:object)->object:
        '字符串 blob 换成长度说明，其余原样'
        if isinstance(节点,dict):
            结果={}
            for 字段名,字段值 in 节点.items():
                if 字段名=='blob' and isinstance(字段值,str):#二进制载荷不落原文
                    结果[字段名]='[binary resource: '+str(len(字段值))+' base64 characters; available to programmatic callers]'
                else:
                    结果[字段名]=资源渲染工具.替换二进制(字段值)
            return 结果
        if isinstance(节点,list):
            return [资源渲染工具.替换二进制(列表项) for 列表项 in 节点]
        return 节点

def 渲染资源结果(服务器:str,资源值:object)->list:
    '渲染资源 JSON，原始二进制只留给程序化调用方'
    渲染=紧凑json编码(资源渲染工具.替换二进制(资源值))
    return [{'type':'text','text':'MCP server: '+服务器+'\n'+渲染}]
