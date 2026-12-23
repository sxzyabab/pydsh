'保留注释风格的配置档插件启停补丁编辑'
from __future__ import annotations
from ....依赖.include import 读取配置,写出配置
from ....工具.原子写入 import 原子替换工具
from ...app启动 import 加载可选补丁
from ..异常 import 注册表错误

__all__=['写入插件启用']

def 写入插件启用(文件名:str,编号:str,模块名:str,启用:bool)->bool:
    """替换最后一条匹配覆盖，或在已有插入之后追加。
    返回文件是否变化"""
    #读不到文件且是不存在时当成空序列，其它错误照常抛
    try:
        文件=open(文件名,'r',encoding='utf-8')
        try:
            文本=文件.read()
        finally:
            文件.close()
    except OSError as 错误:
        if getattr(错误,'errno',None)!=2:
            raise
        文本='[]\n'
    文档=读取配置(文本,文件名)
    if not isinstance(文档,list):
        raise 注册表错误('配置档补丁必须是序列')
    加载可选补丁('dsh',文件名)
    #从末尾找最后一条同 id、非插入、名字相符的覆盖
    目标下标=None
    for 下标 in range(len(文档)-1,-1,-1):
        补丁项=文档[下标]
        if not isinstance(补丁项,dict):
            continue
        if 补丁项.get('id')!=编号:
            continue
        if 'insert' in 补丁项:
            continue
        期望名=补丁项.get('name')
        if 期望名 and 期望名!=模块名:
            continue
        目标下标=下标
        break
    #禁用位已经是目标值就不动文件；否则改最后一条或追加
    if 目标下标 is not None:
        if 文档[目标下标].get('disabled')==(not 启用):
            return False
        文档[目标下标]['disabled']=not 启用
    else:
        文档.append({'id':编号,'disabled':not 启用})
    写出=写出配置(文档,文件名)
    原子替换工具.原子写文件(文件名,写出 if 写出.endswith('\n') else 写出+'\n',{'mode':0o600})
    return True
