"""
Create domain schema and views.

Revision ID: 0001_create_domain_schema
Revises: 
Create Date: 2025-09-27

This migration creates the core tables for the Lifting Analytics application
as well as a few analytic views.  The views are created using raw SQL
statements; during downgrade they are dropped before tables to avoid
dependency issues.
"""

from alembic import op
import sqlalchemy as sa

revision = '0001_create_domain_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ### Create tables ###
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(), nullable=True),
        sa.Column('display_name', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email')
    )

    op.create_table(
        'exercises',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('category', sa.String(), nullable=True),
        sa.Column('equipment', sa.String(), nullable=True),
        sa.Column('is_bodyweight', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'name', name='uq_exercise_user_name')
    )

    op.create_table(
        'workouts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('notes', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_workout_user_date', 'workouts', ['user_id', 'date'])

    op.create_table(
        'sets',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('workout_id', sa.Integer(), nullable=False),
        sa.Column('exercise_id', sa.Integer(), nullable=False),
        sa.Column('set_index', sa.Integer(), nullable=False),
        sa.Column('weight', sa.Numeric(), nullable=False),
        sa.Column('weight_unit', sa.String(), nullable=False, server_default='lb'),
        sa.Column('reps', sa.Numeric(), nullable=False),
        sa.Column('rpe', sa.Numeric(), nullable=True),
        sa.Column('side', sa.String(), nullable=True),
        sa.Column('notes', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['exercise_id'], ['exercises.id']),
        sa.ForeignKeyConstraint(['workout_id'], ['workouts.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('workout_id', 'exercise_id', 'set_index', 'weight', 'reps', name='uq_set_workout_exercise_index_weight_reps')
    )
    op.create_index('ix_set_exercise_workout', 'sets', ['exercise_id', 'workout_id'])

    op.create_table(
        'bodyweight_entries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('bodyweight_kg', sa.Numeric(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'date', name='uq_bodyweight_user_date')
    )

    op.create_table(
        'nutrition_entries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('calories', sa.Integer(), nullable=False),
        sa.Column('protein_g', sa.Numeric(), nullable=True),
        sa.Column('carbs_g', sa.Numeric(), nullable=True),
        sa.Column('fat_g', sa.Numeric(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'date', name='uq_nutrition_user_date')
    )

    op.create_table(
        'program_templates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('notes', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_table(
        'program_template_exercises',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('template_id', sa.Integer(), nullable=False),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('exercise_name', sa.String(), nullable=False),
        sa.Column('sets', sa.Integer(), nullable=False),
        sa.Column('reps', sa.String(), nullable=False),
        sa.Column('rpe_target', sa.String(), nullable=True),
        sa.Column('percent_of_e1rm', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['template_id'], ['program_templates.id']),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_table(
        'one_rep_max_estimates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('exercise_id', sa.Integer(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('epley', sa.Numeric(), nullable=True),
        sa.Column('brzycki', sa.Numeric(), nullable=True),
        sa.Column('lombardi', sa.Numeric(), nullable=True),
        sa.Column('median', sa.Numeric(), nullable=True),
        sa.Column('source_set_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['exercise_id'], ['exercises.id']),
        sa.ForeignKeyConstraint(['source_set_id'], ['sets.id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # ### Create views ###
    # v_pr_per_exercise: For each exercise and date, pick the maximum between weight and the estimated 1RM (Epley formula)
    op.execute(
        """
        CREATE VIEW v_pr_per_exercise AS
        SELECT
            s.exercise_id,
            w.date,
            MAX(
                CASE
                    WHEN s.reps IS NULL OR s.reps = 0 THEN s.weight
                    ELSE s.weight * (1 + s.reps / 30.0)
                END
            ) AS pr_value
        FROM workouts w
        JOIN sets s ON s.workout_id = w.id
        GROUP BY s.exercise_id, w.date;
        """
    )

    # v_weekly_volume_by_exercise: weekly sum of weight*reps grouped by exercise
    op.execute(
        """
        CREATE VIEW v_weekly_volume_by_exercise AS
        SELECT
            s.exercise_id,
            date_trunc('week', w.date)::date AS week_start,
            SUM(s.weight * s.reps) AS weekly_volume
        FROM workouts w
        JOIN sets s ON s.workout_id = w.id
        GROUP BY s.exercise_id, date_trunc('week', w.date)::date;
        """
    )

    # v_rolling_one_rm_30d: 30‑day rolling median of estimated 1RM per exercise
    op.execute(
        """
        CREATE VIEW v_rolling_one_rm_30d AS
        SELECT
            exercise_id,
            date,
            percentile_cont(0.5) WITHIN GROUP (ORDER BY est1rm) OVER (
                PARTITION BY exercise_id
                ORDER BY date
                ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
            ) AS median_30d
        FROM (
            SELECT
                w.date AS date,
                s.exercise_id,
                s.weight * (1 + s.reps / 30.0) AS est1rm
            FROM workouts w
            JOIN sets s ON s.workout_id = w.id
        ) sub;
        """
    )


def downgrade() -> None:
    # ### Drop views in reverse order ###
    op.execute("DROP VIEW IF EXISTS v_rolling_one_rm_30d")
    op.execute("DROP VIEW IF EXISTS v_weekly_volume_by_exercise")
    op.execute("DROP VIEW IF EXISTS v_pr_per_exercise")

    # ### Drop tables ###
    op.drop_table('one_rep_max_estimates')
    op.drop_table('program_template_exercises')
    op.drop_table('program_templates')
    op.drop_table('nutrition_entries')
    op.drop_table('bodyweight_entries')
    op.drop_index('ix_set_exercise_workout', table_name='sets')
    op.drop_table('sets')
    op.drop_index('ix_workout_user_date', table_name='workouts')
    op.drop_table('workouts')
    op.drop_table('exercises')
    op.drop_table('users')