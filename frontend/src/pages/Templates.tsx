import React from 'react';

/**
 * Templates page.
 *
 * This page will eventually allow users to create and manage program
 * templates consisting of exercises, sets, reps and RPE targets.  For
 * now it shows a placeholder message.
 */
export default function Templates() {
  return (
    <div className="p-4" aria-label="Templates page">
      <h1 className="text-2xl font-semibold mb-2">Program Templates</h1>
      <p className="text-gray-600">
        Template management is coming soon!  In the future you will be
        able to create, edit and select custom templates for your
        programs.  Stay tuned.
      </p>
    </div>
  );
}