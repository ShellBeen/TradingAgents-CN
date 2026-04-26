"""
分析师提示词设置组件
"""

import streamlit as st

from tradingagents.utils.logging_manager import get_logger

logger = get_logger('web')


def render_agent_prompt_settings():
    """渲染分析师提示词设置"""

    cached_config = st.session_state.get('form_config') or {}

    if 'prompt_templates' not in st.session_state:
        st.session_state.prompt_templates = cached_config.get('prompt_templates', {}) if cached_config else {}
    if 'active_prompt_template' not in st.session_state:
        st.session_state.active_prompt_template = cached_config.get('active_prompt_template', '') if cached_config else ''

    def _persist_form_config_updates(updates: dict):
        current_analysis_id = st.session_state.get('current_analysis_id', 'form_config_only')
        form_config = st.session_state.get('form_config', {}).copy()
        form_config.update(updates)
        st.session_state.form_config = form_config
        try:
            from utils.smart_session_manager import smart_session_manager
            smart_session_manager.save_analysis_state(
                analysis_id=current_analysis_id,
                status=st.session_state.get('analysis_running', False) and 'running' or 'idle',
                stock_symbol=form_config.get('stock_symbol', ''),
                market_type=form_config.get('market_type', ''),
                form_config=form_config
            )
        except Exception as e:
            logger.warning(f"⚠️ [配置持久化] 保存失败: {e}")

    def _apply_template_to_session(template_data: dict):
        for key in ["market", "news", "fundamentals", "social"]:
            value = template_data.get(key, {})
            if isinstance(value, dict):
                st.session_state[f"prompt_override_text_{key}"] = value.get("text", "")
                st.session_state[f"prompt_override_mode_{key}"] = value.get("mode", "append")
            elif isinstance(value, str):
                st.session_state[f"prompt_override_text_{key}"] = value
                st.session_state[f"prompt_override_mode_{key}"] = "append"

    st.subheader("🧩 分析师提示词")
    st.caption("支持为每个分析师设置提示词，并选择覆盖或追加模式。")

    # 模板管理
    with st.expander("提示词模板"):
        template_names = list(st.session_state.prompt_templates.keys())
        selected_template = st.selectbox(
            "模板",
            options=[""] + template_names,
            index=(template_names.index(st.session_state.active_prompt_template) + 1) if st.session_state.active_prompt_template in template_names else 0,
            format_func=lambda x: x if x else "未选择"
        )

        col_t1, col_t2, col_t3 = st.columns(3)
        with col_t1:
            if st.button("应用模板", use_container_width=True, disabled=not selected_template):
                template_data = st.session_state.prompt_templates.get(selected_template, {})
                _apply_template_to_session(template_data)
                st.session_state.active_prompt_template = selected_template
                _persist_form_config_updates({
                    'prompt_templates': st.session_state.prompt_templates,
                    'active_prompt_template': st.session_state.active_prompt_template
                })
                st.rerun()
        with col_t2:
            if st.button("删除模板", use_container_width=True, disabled=not selected_template):
                st.session_state.prompt_templates.pop(selected_template, None)
                if st.session_state.active_prompt_template == selected_template:
                    st.session_state.active_prompt_template = ""
                _persist_form_config_updates({
                    'prompt_templates': st.session_state.prompt_templates,
                    'active_prompt_template': st.session_state.active_prompt_template
                })
                st.rerun()
        with col_t3:
            new_name = st.text_input("新模板名", value="", placeholder="例如：新闻优先")
            if st.button("保存为新模板", use_container_width=True, disabled=not new_name.strip()):
                template_payload = {}
                for key in ["market", "news", "fundamentals", "social"]:
                    text_val = st.session_state.get(f"prompt_override_text_{key}", "")
                    mode_val = st.session_state.get(f"prompt_override_mode_{key}", "append")
                    if text_val and str(text_val).strip():
                        template_payload[key] = {"text": str(text_val).strip(), "mode": mode_val}
                st.session_state.prompt_templates[new_name.strip()] = template_payload
                st.session_state.active_prompt_template = new_name.strip()
                _persist_form_config_updates({
                    'prompt_templates': st.session_state.prompt_templates,
                    'active_prompt_template': st.session_state.active_prompt_template
                })
                st.rerun()

    # 分析师提示词
    selected_analyst_keys = cached_config.get('selected_analysts', ['market', 'fundamentals'])
    st.info(f"当前选中的分析师: {', '.join(selected_analyst_keys)}")

    def _override_block(agent_key: str, label: str, placeholder: str):
        cached_overrides = cached_config.get('agent_prompt_overrides', {}) if cached_config else {}
        cached_val = cached_overrides.get(agent_key, {})
        default_text = cached_val.get("text", "") if isinstance(cached_val, dict) else (cached_val or "")
        default_mode = cached_val.get("mode", "append") if isinstance(cached_val, dict) else "append"

        if f"prompt_override_text_{agent_key}" not in st.session_state:
            st.session_state[f"prompt_override_text_{agent_key}"] = default_text
        if f"prompt_override_mode_{agent_key}" not in st.session_state:
            st.session_state[f"prompt_override_mode_{agent_key}"] = default_mode

        mode = st.selectbox(
            f"{label} 模式",
            options=["append", "override"],
            index=0 if st.session_state[f"prompt_override_mode_{agent_key}"] == "append" else 1,
            format_func=lambda x: "追加" if x == "append" else "覆盖",
            key=f"prompt_override_mode_{agent_key}"
        )
        text = st.text_area(
            f"{label} 提示词",
            value=st.session_state[f"prompt_override_text_{agent_key}"],
            placeholder=placeholder,
            help="留空则使用默认提示词",
            key=f"prompt_override_text_{agent_key}"
        )
        return {"text": str(text).strip(), "mode": mode} if text and str(text).strip() else None

    overrides = {}
    for key, label, placeholder in [
        ("market", "市场分析师", "例如：重点关注趋势反转与关键支撑位。"),
        ("news", "新闻分析师", "例如：只关注监管政策与公司公告。"),
        ("fundamentals", "基本面分析师", "例如：优先分析现金流与资产负债表。"),
        ("social", "社交媒体分析师", "例如：更关注散户情绪与短期波动。"),
    ]:
        value = _override_block(key, label, placeholder)
        if value:
            overrides[key] = value

    st.session_state.agent_prompt_overrides = overrides
    _persist_form_config_updates({
        'agent_prompt_overrides': overrides,
        'prompt_templates': st.session_state.get('prompt_templates', {}),
        'active_prompt_template': st.session_state.get('active_prompt_template', '')
    })
