'工作区选择器对话框脚注的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='workspace-picker'
前缀=f'[data-dsh-css="{样式模块}"]'

#采纳失败对话框的页脚与报文；对话框本体是共用模态
样式文本=f'''
{前缀}.modalAction{{ {样式({'最小宽度':f'72{像素}'})} }}

{前缀}.modalError,{前缀}.menuStatus{{ {样式({
    '上外边距':f'8{像素}','字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.modalError{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.menuStatus{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'工作区选择器样式',
}]
