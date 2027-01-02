import { createContext, useContext } from 'react';
import { CALENDARS, type Calendar } from '@/shared/lib/calendars';

/** Filled by the session, from the user's profile. */
export const CalendarContext = createContext<Calendar>(CALENDARS.gregorian);

/** The user's main calendar. Show dates only through it. */
export const useCalendar = () => useContext(CalendarContext);
