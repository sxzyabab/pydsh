'机器人对话框的样式：标题行、说明、滚动正文、页脚与字段。选择器写成成品，自带 data-dsh-css 前缀'
lazy from pywebbridge.样式 import 样式,像素

__all__=['样式模块','前缀','样式文本','所有样式']

样式模块='im-connector-dialog'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.浮层{{ {样式({'显示':'contents'})} }}

/* 卡片还带着模态的样式模块；类名加一层压过模态几何，不改它的属性 */
.dialog.框{{ {样式({'宽度':f'min(480{像素}, 100%)','最大高度':'100%'})} }}

{前缀}.段{{ {样式({'显示':'flex','弹性方向':'column','间距':f'12{像素}'})} }}

{前缀}.段标题{{ {样式({
    '外边距':0,'字号':f'14{像素}','行高':f'20{像素}','字重':500,
    '颜色':'var(--dsw-alias-label-primary)',
})} }}

{前缀}.字段{{ {样式({'显示':'flex','弹性方向':'column','间距':f'6{像素}','最小宽度':0})} }}

{前缀}.字段标签{{ {样式({'字号':f'13{像素}','行高':f'20{像素}','颜色':'var(--dsw-alias-label-primary)'})} }}

{前缀}.输入{{ {样式({
    '显示':'block','盒模型':'border-box','宽度':'100%','最小宽度':0,'高度':f'40{像素}',
    '内边距':f'0 14{像素}','边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':'var(--dsw-radius-md)','轮廓':'none',
    '背景':'var(--dsw-alias-bg-layer-3)','字体':'inherit',
    '字号':f'13{像素}','行高':f'20{像素}','颜色':'var(--dsw-alias-label-primary)',
})} }}

{前缀}.输入:focus{{ {样式({
    '边框颜色':'var(--dsw-alias-state-business-primary)',
    '盒阴影':'inset 0 0 0 0.5px var(--dsw-alias-state-business-primary)',
})} }}

{前缀}.输入:disabled{{ {样式({'颜色':'var(--dsw-alias-label-tertiary)','光标':'default'})} }}

{前缀}.提示{{ {样式({'外边距':0,'字号':f'12{像素}','行高':f'18{像素}','颜色':'var(--dsw-alias-label-tertiary)'})} }}

{前缀}.问题{{ {样式({'外边距':0,'字号':f'12{像素}','行高':f'18{像素}','颜色':'var(--dsw-alias-state-error-primary)'})} }}

{前缀}.选择{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between','间距':f'8{像素}',
    '盒模型':'border-box','宽度':'100%','高度':f'40{像素}','内边距':f'0 12{像素} 0 14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':'var(--dsw-radius-md)','轮廓':'none',
    '背景':'var(--dsw-alias-bg-layer-3)','字体':'inherit',
    '字号':f'13{像素}','颜色':'var(--dsw-alias-label-primary)',
    '文本对齐':'left','光标':'pointer',
})} }}

{前缀}.选择值{{ {样式({'最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap'})} }}

{前缀}.选择空{{ {样式({'颜色':'var(--dsw-alias-label-caption)'})} }}

{前缀}.路径行{{ {样式({'显示':'flex','交叉轴对齐':'center','间距':f'8{像素}','最小宽度':0})} }}

{前缀}.路径行框{{ {样式({'弹性':1})} }}

{前缀}.路径钮{{ {样式({
    '弹性':'none','宽度':f'40{像素}','高度':f'40{像素}','内边距':0,
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':'var(--dsw-radius-md)','背景':'transparent',
    '颜色':'var(--dsw-alias-label-secondary)','光标':'pointer',
})} }}

{前缀}.卡片组{{ {样式({'显示':'flex','弹性方向':'column','间距':f'8{像素}'})} }}

{前缀}.选项卡{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'12{像素}','盒模型':'border-box',
    '宽度':'100%','内边距':f'12{像素} 14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':'var(--dsw-radius-lg)','背景':'transparent','字体':'inherit',
    '文本对齐':'left','颜色':'var(--dsw-alias-label-primary)','光标':'pointer',
})} }}

@media (hover: hover){{
    {前缀}.选项卡:hover{{ {样式({'背景':'var(--dsw-alias-interactive-bg-hover)'})} }}
}}

{前缀}.选项卡[aria-checked='true']{{ {样式({
    '边框颜色':'var(--dsw-alias-state-business-primary)',
    '盒阴影':'inset 0 0 0 0.5px var(--dsw-alias-state-business-primary)',
})} }}

{前缀}.选项卡画稿{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'32{像素}','高度':f'32{像素}','颜色':'var(--dsw-alias-label-secondary)',
})} }}

{前缀}.选项卡文{{ {样式({'显示':'flex','弹性方向':'column','间距':f'2{像素}','最小宽度':0})} }}

{前缀}.选项卡题{{ {样式({'字号':f'14{像素}','行高':f'20{像素}','字重':500})} }}

{前缀}.选项卡述{{ {样式({'字号':f'12{像素}','行高':f'18{像素}','颜色':'var(--dsw-alias-label-tertiary)'})} }}

{前缀}.扫码区{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'center','间距':f'12{像素}',
    '上内边距':f'4{像素}','文本对齐':'center',
})} }}

{前缀}.码框{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'200{像素}','高度':f'200{像素}','盒模型':'border-box',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':'var(--dsw-radius-lg)','背景':'var(--dsw-alias-bg-layer-1)',
    '溢出':'hidden',
})} }}

{前缀}.码{{ {样式({'显示':'block','宽度':'100%','高度':'100%'})} }}

{前缀}.码警示{{ {样式({'颜色':'var(--dsw-alias-state-warn-primary)'})} }}

{前缀}.验证码{{ {样式({'外边距':0,'字号':f'13{像素}','行高':f'20{像素}','颜色':'var(--dsw-alias-label-secondary)'})} }}

{前缀}.指引{{ {样式({
    '最大宽度':f'340{像素}','外边距':0,'字号':f'14{像素}','行高':f'22{像素}',
    '颜色':'var(--dsw-alias-label-primary)',
})} }}

{前缀}.链接动作{{ {样式({
    '显示':'flex','弹性换行':'wrap','主轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.等待行{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}','外边距':0,
    '字号':f'13{像素}','行高':f'20{像素}','颜色':'var(--dsw-alias-label-tertiary)',
})} }}

{前缀}.失败{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}','外边距':0,
    '字号':f'13{像素}','行高':f'20{像素}','颜色':'var(--dsw-alias-state-error-primary)',
})} }}

{前缀}.失败细{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}','颜色':'var(--dsw-alias-label-secondary)',
    '溢出换行':'anywhere',
})} }}

{前缀}.成品卡{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'4{像素}',
    '内边距':f'12{像素} 14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':'var(--dsw-radius-lg)',
})} }}

{前缀}.成品标题{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center','间距':f'8{像素}',
    '字号':f'14{像素}','行高':f'20{像素}','字重':500,
})} }}

{前缀}.成品附注{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':'var(--dsw-alias-label-tertiary)','溢出换行':'anywhere',
})} }}

{前缀}.就绪{{ {样式({'显示':'flex','弹性方向':'column','间距':f'8{像素}','字号':f'13{像素}','行高':f'20{像素}'})} }}

{前缀}.就绪行{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}','外边距':0,
    '字号':f'13{像素}','行高':f'20{像素}','颜色':'var(--dsw-alias-label-secondary)',
})} }}

{前缀}.问题列{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

{前缀}.问题项{{ {样式({'显示':'flex','弹性方向':'column','间距':f'2{像素}','左内边距':f'18{像素}'})} }}

{前缀}.问题细{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':'var(--dsw-alias-label-tertiary)','溢出换行':'anywhere',
})} }}

{前缀}.问题链接{{ {样式({
    '自身交叉轴对齐':'flex-start','颜色':'var(--dsw-alias-link)','字重':500,
    '文本装饰':'none',
})} }}

{前缀}.勾选框{{ {样式({'显示':'inline-flex','交叉轴对齐':'center','间距':f'8{像素}'})} }}

{前缀}.页脚{{ {样式({'显示':'flex','主轴对齐':'flex-end','间距':f'8{像素}'})} }}

{前缀}.危险{{ {样式({
    '颜色':'var(--dsw-alias-state-error-primary)',
    '--dsh-button-outline-color':'color-mix(in srgb, var(--dsw-alias-state-error-primary) 30%, transparent)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'即时通讯绑定对话框样式',
}]
