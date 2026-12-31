'Claude Code 模组条带的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='dsh-client-ui-claude-code-mods-band'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.band{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '内边距':f'6{像素} 10{像素}','边框圆角':f'8{像素}',
    '背景':'var(--dsw-alias-bg-layer-1, transparent)',
    '颜色':变量('dsw-alias-label-primary'),
    '字体族':'var(--dsw-font-mono, ui-monospace, SFMono-Regular, Menlo, monospace)',
    '字号':f'12{像素}','行高':f'18{像素}','空白':'pre-wrap',
})} }}

{前缀} .box{{ {样式({
    '显示':'flex','最小宽度':0,
})} }}

{前缀} .box[data-direction='row']{{ {样式({
    '弹性方向':'row','弹性换行':'wrap','交叉轴对齐':'center',
})} }}

{前缀} .box[data-direction='column']{{ {样式({
    '弹性方向':'column',
})} }}

{前缀} .box[data-border]{{ {样式({
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'6{像素}',
})} }}

{前缀} .text{{ {样式({
    '显示':'inline',
})} }}

{前缀} .text[data-bold]{{ {样式({
    '字重':600,
})} }}

{前缀} .text[data-dim]{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀} .text[data-italic]{{ {样式({
    '字体样式':'italic',
})} }}

{前缀} .text[data-underline]{{ {样式({
    '文本装饰':'underline',
})} }}

{前缀} [data-color='yellow']{{ {样式({'颜色':变量('dsw-alias-state-warn-primary')})} }}
{前缀} [data-color='red']{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}
{前缀} [data-color='green']{{ {样式({'颜色':变量('dsw-alias-state-success-primary')})} }}
{前缀} [data-color='cyan'],
{前缀} [data-color='blue']{{ {样式({'颜色':变量('dsw-alias-button-info-fill')})} }}
{前缀} [data-color='magenta']{{ {样式({'颜色':变量('dsw-alias-state-business-primary')})} }}
{前缀} [data-color='gray']{{ {样式({'颜色':变量('dsw-alias-label-tertiary')})} }}
{前缀} [data-color='white'],
{前缀} [data-color='black']{{ {样式({'颜色':变量('dsw-alias-label-primary')})} }}

{前缀} .box[data-border][data-color='yellow']{{ {样式({'边框颜色':变量('dsw-alias-state-warn-primary')})} }}
{前缀} .box[data-border][data-color='red']{{ {样式({'边框颜色':变量('dsw-alias-state-error-primary')})} }}
{前缀} .box[data-border][data-color='green']{{ {样式({'边框颜色':变量('dsw-alias-state-success-primary')})} }}
{前缀} .box[data-border][data-color='cyan'],
{前缀} .box[data-border][data-color='blue']{{ {样式({'边框颜色':变量('dsw-alias-button-info-fill')})} }}
{前缀} .box[data-border][data-color='magenta']{{ {样式({'边框颜色':变量('dsw-alias-state-business-primary')})} }}

{前缀} .button{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '外边距':f'0 2{像素}','内边距':f'1{像素} 8{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'6{像素}','背景':'transparent',
    '颜色':'inherit','字体':'inherit','行高':f'16{像素}','光标':'pointer',
})} }}

{前缀} .button:hover,
{前缀} .button:focus-visible{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀} .button:disabled{{ {样式({
    '光标':'default','不透明度':0.6,
})} }}

{前缀} .hotkey{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'字号':f'11{像素}',
})} }}

{前缀} .notice{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),'字号':f'11{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ClaudeCode模组条带样式',
}]
