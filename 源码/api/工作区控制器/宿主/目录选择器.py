'宿主目录选择的远程拥有者。能力不够的动词直接拒绝，不拿另一种能力去近似'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....依赖.cordis import 服务
lazy from ..异常 import 远程错误,工作区失败工具
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['目录选择器控制器']

def 单段名称合格(名称:object)->bool:
    '目录名必须是不含分隔符的一段，既不能空白也不能是点段'
    if not isinstance(名称,str):
        return False
    修剪=名称.strip()
    return len(修剪)>0 and 修剪!='.' and 修剪!='..' and '/' not in 名称 and '\\' not in 名称


class 目录选择器控制器(服务):
    '把 ctx.directoryPicker 投影成 directoryPicker 命名空间的线路动词'
    依赖=['directoryPicker']#抽象目录选择缝

    def __init__(自身,上下文:上下文,配置:object=None):
        '以 directoryPickerController 登记。配置由加载器传入，本服务不读它'
        super().__init__(上下文,'directoryPickerController')

    def 选取目录(自身,信号:object)->object:
        '打开宿主系统选择器。取消时返回空。信号是调用方寿命'
        能力=自身.要求能力('native','选取目录')#必须是原生选择
        try:
            return 能力.选取(None)
        except Exception as 错误:
            raise 工作区失败工具.可取消失败(错误,信号,'目录选择已中止','目录选择失败')

    def 列出目录(自身,路径:str|None,信号:object)->dict:
        '列一层目录。路径省略时列家目录。信号中止后端扫描'
        能力=自身.要求能力('browse','列出目录')#必须能浏览
        try:
            return 能力.列出(路径,None).转字典()#线路出口一次转回原键名
        except Exception as 错误:
            raise 工作区失败工具.可取消失败(错误,信号,'目录列举已中止')

    def 创建目录(自身,路径:object,名称:object)->str:
        '在已有父目录下创建一个单段、非空白的子目录'
        if not 单段名称合格(名称) or not isinstance(路径,str):
            raise 远程错误(
                'gateway/bad-request',
                '创建目录 的载荷非法',
                {'issues':[{'message':'创建目录 需要一个非空白的单段路径名'}]},
            )
        能力=自身.要求能力('browse','创建目录')
        try:
            return 能力.创建目录(路径,名称)#新目录绝对路径
        except Exception as 错误:
            raise 工作区失败工具.浏览失败(错误)

    def 要求能力(自身,种类:str,方法名:str)->object:
        '返回这个动词需要的能力。当前后端种类不对则 directory-picker/unavailable'
        能力=自身.ctx.directoryPicker.能力()
        if 能力.种类!=种类:
            raise 远程错误(
                'directory-picker/unavailable',
                f'directoryPicker.{方法名} 需要 {种类} 能力；已组合的选择器提供的是 "{能力.种类}"',
                {'capability':能力.种类},
            )
        return 能力
