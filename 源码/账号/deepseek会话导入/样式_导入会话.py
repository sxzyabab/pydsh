'导入会话的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='ImportSessions'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.trigger{{ {样式({
    '弹性':'none','显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'36{像素}','高度':f'36{像素}','内边距':0,'盒模型':'border-box',
    '边框':f'0.5{像素} solid transparent',
    '边框圆角':变量('dsw-radius-md'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
})} }}

{前缀}.trigger.wide{{ {样式({
    '宽度':f'38{像素}','高度':f'38{像素}',
    '边框颜色':变量('dsw-alias-border-l3'),
    '背景':变量('dsw-alias-button-elevated-fill'),
})} }}

@media (hover: hover){{
    {前缀}.trigger:hover{{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}

    {前缀}.trigger.wide:hover{{ {样式({
        '背景':变量('dsw-alias-button-floating-hover'),
    })} }}
}}

{前缀}.trigger:focus-visible{{ {样式({
    '轮廓':f'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.fields{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}',
})} }}

{前缀}.field{{ {样式({
    '显示':'grid','网格列模板':f'72{像素} minmax(0, 1fr)',
    '交叉轴对齐':'center','间距':f'12{像素}','最小高度':f'32{像素}',
})} }}

{前缀}.label{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','行高':f'20{像素}',
})} }}

{前缀}.value{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.fileName{{ {样式({
    '最小宽度':0,'溢出':'hidden','空白':'nowrap','文本溢出':'ellipsis',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}','行高':f'22{像素}',
})} }}

{前缀}.fileSize{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.fileButton{{ {样式({
    '弹性':'none','空白':'nowrap',
})} }}

{前缀}.hiddenInput{{ {样式({
    '显示':'none',
})} }}

{前缀}.workspaceButton{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '最小宽度':0,'最大宽度':'100%','高度':f'32{像素}',
    '内边距':f'0 10{像素}','盒模型':'border-box',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-button-elevated-fill'),
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}','行高':f'22{像素}','光标':'pointer',
})} }}

{前缀}.workspaceButton > svg{{ {样式({
    '弹性':'none',
})} }}

{前缀}.workspaceButton:disabled{{ {样式({
    '光标':'default','不透明度':0.6,
})} }}

@media (hover: hover){{
    {前缀}.workspaceButton:not(:disabled):hover{{ {样式({
        '背景':变量('dsw-alias-button-floating-hover'),
    })} }}
}}

{前缀}.workspaceButton:focus-visible{{ {样式({
    '轮廓':f'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.workspaceTitle{{ {样式({
    '最小宽度':0,'溢出':'hidden','空白':'nowrap','文本溢出':'ellipsis',
})} }}

{前缀}.error{{ {样式({
    '上外边距':f'12{像素}','字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.summary{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'6{像素}',
    '字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),'溢出换行':'anywhere',
})} }}

{前缀}.summary p{{ {样式({
    '外边距':0,
})} }}

{前缀}.progress{{ {样式({
    '显示':'block','宽度':'100%','高度':f'6{像素}','上外边距':f'16{像素}',
    '强调色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.dialog{{ {样式({
    '宽度':f'min(32rem, calc(100% - 2rem))',
    '最大高度':f'calc(100% - 2rem)','内边距':'1rem',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':'var(--dsw-alias-bg-primary, Canvas)',
    '颜色':变量('dsw-alias-label-primary'),'盒模型':'border-box',
})} }}

{前缀}.dialogTitle{{ {样式({
    '外边距':'0 0 0.5rem','字号':'1rem','行高':'1.5rem',
})} }}

{前缀}.footer{{ {样式({
    '显示':'flex','主轴对齐':'flex-end','间距':'0.5rem','上外边距':'1rem',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'导入会话样式',
}]
