"""Initial database schema

Revision ID: 001_initial
Revises: 
Create Date: 2026-06-09

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Data source table
    op.create_table(
        'data_source',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('code', sa.String(50), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('source_type', sa.String(20), nullable=False),
        sa.Column('status', sa.String(20), nullable=True, default='real'),
        sa.Column('is_enabled', sa.Boolean(), nullable=True, default=True),
        sa.Column('is_real_data', sa.Boolean(), nullable=True, default=True),
        sa.Column('environment', sa.String(20), nullable=True, default='production'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('config_json', sa.JSON(), nullable=True),
        sa.Column('last_success_at', sa.DateTime(), nullable=True),
        sa.Column('last_failed_at', sa.DateTime(), nullable=True),
        sa.Column('last_error_message', sa.Text(), nullable=True),
        sa.Column('last_error_trace_id', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code'),
    )
    op.create_index('ix_data_source_code', 'data_source', ['code'])
    
    # Raw payload table
    op.create_table(
        'raw_payload',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('source_code', sa.String(50), nullable=False),
        sa.Column('source_type', sa.String(20), nullable=False),
        sa.Column('payload_json', sa.JSON(), nullable=False),
        sa.Column('source_ip', sa.String(50), nullable=True),
        sa.Column('received_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('is_valid', sa.Boolean(), nullable=True, default=True),
        sa.Column('validation_error', sa.Text(), nullable=True),
        sa.Column('trace_id', sa.String(100), nullable=True),
        sa.Column('processed', sa.Boolean(), nullable=True, default=False),
        sa.Column('processed_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_raw_payload_source_code', 'raw_payload', ['source_code'])
    op.create_index('ix_raw_payload_received_at', 'raw_payload', ['received_at'])
    op.create_index('ix_raw_payload_trace_id', 'raw_payload', ['trace_id'])
    
    # Metric snapshot table
    op.create_table(
        'metric_snapshot',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('market', sa.String(50), nullable=False),
        sa.Column('region', sa.String(50), nullable=True),
        sa.Column('country_code', sa.String(10), nullable=True),
        sa.Column('country_name', sa.String(100), nullable=True),
        sa.Column('brand', sa.String(50), nullable=False),
        sa.Column('metric_name', sa.String(100), nullable=False),
        sa.Column('metric_value', sa.Numeric(20, 2), nullable=False),
        sa.Column('metric_unit', sa.String(20), nullable=True),
        sa.Column('collected_at', sa.DateTime(), nullable=False),
        sa.Column('source_code', sa.String(50), nullable=False),
        sa.Column('raw_payload_id', sa.Integer(), nullable=True),
        sa.Column('is_stale', sa.Boolean(), nullable=True, default=False),
        sa.Column('extra_data', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['raw_payload_id'], ['raw_payload.id'], ondelete='SET NULL'),
    )
    op.create_index('ix_metric_snapshot_market', 'metric_snapshot', ['market'])
    op.create_index('ix_metric_snapshot_brand', 'metric_snapshot', ['brand'])
    op.create_index('ix_metric_snapshot_metric_name', 'metric_snapshot', ['metric_name'])
    op.create_index('ix_metric_snapshot_collected_at', 'metric_snapshot', ['collected_at'])
    op.create_index('ix_metric_snapshot_source_code', 'metric_snapshot', ['source_code'])
    op.create_index('ix_metric_snapshot_country_code', 'metric_snapshot', ['country_code'])
    
    # Dashboard cache table
    op.create_table(
        'dashboard_cache',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('cache_key', sa.String(100), nullable=False),
        sa.Column('cache_json', sa.JSON(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('is_stale', sa.Boolean(), nullable=True, default=False),
        sa.Column('source_summary', sa.JSON(), nullable=True),
        sa.Column('cache_version', sa.String(20), nullable=True, default='v1'),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('cache_key'),
    )
    op.create_index('ix_dashboard_cache_key', 'dashboard_cache', ['cache_key'])
    
    # Alert event table
    op.create_table(
        'alert_event',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('alert_level', sa.String(20), nullable=False),
        sa.Column('alert_type', sa.String(50), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('market', sa.String(50), nullable=True),
        sa.Column('source_code', sa.String(50), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, default='active'),
        sa.Column('first_seen_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('last_seen_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('resolved_at', sa.DateTime(), nullable=True),
        sa.Column('resolved_by', sa.String(100), nullable=True),
        sa.Column('resolution_note', sa.Text(), nullable=True),
        sa.Column('occurrence_count', sa.Integer(), nullable=True, default=1),
        sa.Column('metadata', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_alert_event_level', 'alert_event', ['alert_level'])
    op.create_index('ix_alert_event_market', 'alert_event', ['market'])
    op.create_index('ix_alert_event_source_code', 'alert_event', ['source_code'])
    
    # Metric definition table
    op.create_table(
        'metric_definition',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('metric_name', sa.String(100), nullable=False),
        sa.Column('metric_display_name', sa.String(200), nullable=True),
        sa.Column('metric_display_name_en', sa.String(200), nullable=True),
        sa.Column('metric_category', sa.String(50), nullable=True),
        sa.Column('metric_unit', sa.String(20), nullable=True),
        sa.Column('value_type', sa.String(20), nullable=True, default='number'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('description_en', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=True, default=True),
        sa.Column('sort_order', sa.Integer(), nullable=True, default=0),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('metric_name'),
    )
    
    # Market definition table
    op.create_table(
        'market_definition',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('market_code', sa.String(20), nullable=False),
        sa.Column('market_name', sa.String(100), nullable=True),
        sa.Column('market_name_en', sa.String(100), nullable=True),
        sa.Column('region', sa.String(50), nullable=True),
        sa.Column('country_code', sa.String(10), nullable=True),
        sa.Column('country_name', sa.String(100), nullable=True),
        sa.Column('country_name_en', sa.String(100), nullable=True),
        sa.Column('timezone', sa.String(50), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=True, default=True),
        sa.Column('sort_order', sa.Integer(), nullable=True, default=0),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('market_code'),
    )
    
    # Brand definition table
    op.create_table(
        'brand_definition',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('brand_code', sa.String(20), nullable=False),
        sa.Column('brand_name', sa.String(100), nullable=True),
        sa.Column('brand_name_en', sa.String(100), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=True, default=True),
        sa.Column('sort_order', sa.Integer(), nullable=True, default=0),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('brand_code'),
    )
    
    # API request log table
    op.create_table(
        'api_request_log',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('path', sa.String(500), nullable=False),
        sa.Column('method', sa.String(10), nullable=False),
        sa.Column('status_code', sa.Integer(), nullable=False),
        sa.Column('duration_ms', sa.Numeric(10, 2), nullable=False),
        sa.Column('client_ip', sa.String(50), nullable=True),
        sa.Column('user_agent', sa.String(500), nullable=True),
        sa.Column('request_size', sa.Integer(), nullable=True),
        sa.Column('response_size', sa.Integer(), nullable=True),
        sa.Column('trace_id', sa.String(100), nullable=True),
        sa.Column('error_message', sa.String(1000), nullable=True),
        sa.Column('user_id', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_api_request_log_path', 'api_request_log', ['path'])
    op.create_index('ix_api_request_log_status_code', 'api_request_log', ['status_code'])
    op.create_index('ix_api_request_log_trace_id', 'api_request_log', ['trace_id'])


def downgrade() -> None:
    op.drop_table('api_request_log')
    op.drop_table('brand_definition')
    op.drop_table('market_definition')
    op.drop_table('metric_definition')
    op.drop_table('alert_event')
    op.drop_table('dashboard_cache')
    op.drop_table('metric_snapshot')
    op.drop_table('raw_payload')
    op.drop_table('data_source')
