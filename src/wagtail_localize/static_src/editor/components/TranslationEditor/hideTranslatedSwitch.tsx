import React, { FunctionComponent } from 'react';
import ReactDOM from 'react-dom';
import gettext from 'gettext';

import Icon from '../../../common/components/Icon';

import { Segment, SegmentOverride, StringTranslation } from '.';
import { segmentKey } from './segments';

// IDs of the segments the switch hides: everything with nothing left to do.
// Kept in view: untranslated, errored or still saving strings, synchronised
// values whose override failed, related objects without a complete
// translation, and any segment being edited (hiding it would drop the draft).
export const getTranslatedSegmentIds = ({
    segments,
    stringTranslations,
    segmentOverrides,
    editingSegments,
}: {
    segments: Segment[];
    stringTranslations: Map<number, StringTranslation>;
    segmentOverrides: Map<number, SegmentOverride>;
    editingSegments: Set<number>;
}): Set<string> => {
    const isDone = (segment: Segment): boolean => {
        if (editingSegments.has(segment.id)) {
            return false;
        }

        switch (segment.type) {
            case 'string': {
                const translation = stringTranslations.get(segment.id);
                return (
                    !!translation &&
                    !translation.isSaving &&
                    !translation.isErrored
                );
            }
            case 'synchronised_value': {
                const override = segmentOverrides.get(segment.id);
                return !override || (!override.isSaving && !override.isErrored);
            }
            case 'related_object': {
                if (!segment.dest) {
                    return false;
                }
                const progress = segment.translationProgress;
                return (
                    progress === null ||
                    progress.translatedSegments === progress.totalSegments
                );
            }
        }
    };

    return new Set(segments.filter(isDone).map(segmentKey));
};

// Kept per browser in localStorage, like Wagtail's own `wagtail:minimap-expanded`.
// Storage can throw (disabled, private mode); the switch then just isn't
// remembered, the same fallback Wagtail uses.
const STORAGE_KEY = 'wagtail-localize:hide-translated';

// The slot the edit_translation.html template leaves in the page header,
// which sits outside the editor's own root element.
const getSwitchSlot = () =>
    document.querySelector('.js-translation-editor-header-tools');

export const readHideTranslated = (): boolean => {
    // A template override without the slot can't show the switch, so a
    // remembered "on" must not hide segments the user can't bring back
    if (!getSwitchSlot()) {
        return false;
    }
    try {
        return localStorage.getItem(STORAGE_KEY) === 'true';
    } catch {
        return false;
    }
};

export const storeHideTranslated = (checked: boolean) => {
    try {
        localStorage.setItem(STORAGE_KEY, String(checked));
    } catch {
        // Not remembered, see above
    }
};

interface HideTranslatedSwitchProps {
    checked: boolean;
    onChange: (checked: boolean) => void;
}

const HideTranslatedSwitch: FunctionComponent<HideTranslatedSwitchProps> = ({
    checked,
    onChange,
}) => {
    const slot = getSwitchSlot();

    if (!slot) {
        return null;
    }

    return ReactDOM.createPortal(
        <label className="switch w-my-0">
            <span className="w-mr-1">{gettext('Hide translated')}</span>
            <input
                type="checkbox"
                checked={checked}
                onChange={(event) => onChange(event.target.checked)}
            />
            <span className="switch__toggle">
                <Icon name="check" className="switch__icon" />
            </span>
        </label>,
        slot
    );
};

export default HideTranslatedSwitch;
