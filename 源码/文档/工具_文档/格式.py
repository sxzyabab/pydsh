'Office 工具接受的格式，以及模式表达不了的参数规则'
from __future__ import annotations
lazy import re
lazy from ...内核.工具 import 工具参数错误
__all__=['转换输出','输出格式','重算格式','文档参数工具','技能名形态']

族表={
    'doc':'text','docx':'text','odt':'text',
    'xls':'spreadsheet','xlsx':'spreadsheet','ods':'spreadsheet',
    'ppt':'presentation','pptx':'presentation','odp':'presentation',
    'pdf':'pdf',
}
转换输出={
    'text':('pdf','docx','odt','txt'),
    'spreadsheet':('pdf','xlsx','ods','csv'),
    'presentation':('pdf','pptx','odp'),
}
输出格式=('pdf','docx','odt','txt','xlsx','ods','csv','pptx','odp')
重算格式=('xlsx','ods')

class 文档参数工具:
    '核对 Office 工具参数名，并按路径判定文档族'

    @staticmethod
    def 检查参数名(工具名:str,参数:dict,已声明:dict):
        '别的 Office 工具才接受的键，要指出该用哪个工具'
        for 键 in 参数:
            if 键 in 已声明[工具名]:
                continue
            归属=[其他 for 其他 in 已声明 if 键 in 已声明[其他]]
            if len(归属)==0:
                raise 工具参数错误([工具名+' 不接受 '+键])
            raise 工具参数错误([键+' 只适用于 '+' 或 '.join(归属)])


    @staticmethod
    def 输入族(操作:str,路径:str)->str:
        '按扩展名选文档族。不接受的组合直接拒绝'
        名字=路径[max(路径.rfind('/'),路径.rfind('\\'))+1:]
        点=名字.rfind('.')
        if 点<=0:
            扩展=''
        else:
            扩展=名字[点+1:].lower()
        族=族表[扩展] if 扩展 in 族表 else None
        if 操作=='recalculate':
            if 族!='spreadsheet':
                raise 工具参数错误(['不能重算 "'+路径+'"：重算只接受 xls、xlsx 或 ods 工作簿'])
            return 族
        if 族 is None or (族=='pdf' and 操作=='convert'):
            if 操作=='render':
                接受='doc、docx、odt、xls、xlsx、ods、ppt、pptx、odp 或 pdf'
            else:
                接受='doc、docx、odt、xls、xlsx、ods、ppt、pptx 或 odp'
            raise 工具参数错误(['不能执行 '+操作+' "'+路径+'"：'+操作+' 接受 '+接受+' 文件'])
        return 族

技能名形态=re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*\Z')
