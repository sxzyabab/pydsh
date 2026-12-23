'Office 工具接受的格式，以及模式表达不了的参数规则'
from __future__ import annotations
import re
from ...内核.工具 import 工具参数错误
__all__=['转换输出','输出格式','重算格式','检查参数名','扩展名','输入族','检查渲染参数','检查转换参数','技能名形态']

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

def 检查参数名(工具名:str,参数:dict,已声明:dict):
    '别的 Office 工具才接受的键，要指出该用哪个工具'
    for 键 in 参数:
        if 键 in 已声明[工具名]:
            continue
        归属=[其他 for 其他 in 已声明 if 键 in 已声明[其他]]
        if len(归属)==0:
            raise 工具参数错误([工具名+' 不接受 '+键])
        raise 工具参数错误([键+' 只适用于 '+' 或 '.join(归属)])

def 扩展名(路径:str)->str:
    '不带点的小写扩展名。没有则空串'
    名字=路径[max(路径.rfind('/'),路径.rfind('\\'))+1:]
    点=名字.rfind('.')
    if 点<=0:
        return ''
    return 名字[点+1:].lower()

def 输入族(操作:str,路径:str)->str:
    '按扩展名选文档族。不接受的组合直接拒绝'
    扩展=扩展名(路径)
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

def 检查渲染参数(参数:dict,族:str):
    '页码、工作表和分辨率。模式只检查了类型'
    if 'pages' in 参数 and 参数['pages'] is not None:
        页=参数['pages']
        if 族=='spreadsheet':
            raise 工具参数错误(['pages 不适用于电子表格；请改用 sheet 和 range'])
        if len(页)==0 or len(set(页))!=len(页) or any((type(号) is not int) or 号<1 for 号 in 页):
            raise 工具参数错误(['pages 必须列出互异的、从 1 起算的页码'])
    if 族!='spreadsheet' and 参数.get('sheet') is not None:
        raise 工具参数错误(['sheet 只适用于电子表格'])
    if 参数.get('range') is not None and 参数.get('sheet') is None:
        raise 工具参数错误(['range 需要 sheet'])
    if 参数.get('sheet') is not None and 参数['sheet'].strip()=='':
        raise 工具参数错误(['sheet 必须是工作表的准确名称'])
    if 'dpi' in 参数 and 参数['dpi'] is not None:
        分辨率=参数['dpi']
        if type(分辨率) is not int or 分辨率<24 or 分辨率>600:
            raise 工具参数错误(['dpi 必须是 24 到 600 的整数'])

def 检查转换参数(参数:dict,族:str):
    '输出格式必须属于这一族。工作表只给 CSV'
    接受=转换输出[族]
    if 参数['format'] not in 接受:
        raise 工具参数错误(['不能把 "'+参数['input']+'" 转换为 '+参数['format']+'：此文件可转换为 '+', '.join(接受)])
    if 参数.get('sheet') is not None and 参数['format']!='csv':
        raise 工具参数错误(['sheet 只适用于 CSV 转换'])
    if 参数.get('sheet') is not None and 参数['sheet'].strip()=='':
        raise 工具参数错误(['sheet 必须是工作表的准确名称'])

技能名形态=re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*\Z')
