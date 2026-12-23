'Windows ACL 工作区与私有临时能力的规范目录边界检查'
from __future__ import annotations
import os
from .异常 import 访问控制错误

def 包含目录(根:str,候选:str)->bool:
    '`根` 是否与 `候选` 为同一规范目录，或包含它'
    规范根=os.path.realpath(根)
    规范候选=os.path.realpath(候选)
    try:
        相对=os.path.relpath(规范候选,规范根)
    except ValueError:#Windows 跨盘没有相对路径，不同挂载点互不包含
        return False
    if 相对=='.':#同一规范目录
        return True
    if os.path.isabs(相对):
        return False
    if 相对=='..' or 相对.startswith('..'+os.sep):
        return False
    return True

def 断言临时根在工作区外(工作区根:str,临时根:str):
    '拒绝位于工作区内的临时父目录：其下创建的每个子目录都会继承常驻工作区能力'
    if 包含目录(工作区根,临时根):
        raise 访问控制错误('Windows ACL 的临时根必须在工作区之外')

def 断言私有临时不相交(可写目录列表:list,临时目录:str):
    '拒绝实际私有临时目录与任一可写目录重叠：任一方向的继承都会把两种能力合并'
    for 可写目录 in 可写目录列表:
        if 包含目录(可写目录,临时目录) or 包含目录(临时目录,可写目录):
            raise 访问控制错误('AclSandbox 的私有临时目录必须与可写目录不相交')
