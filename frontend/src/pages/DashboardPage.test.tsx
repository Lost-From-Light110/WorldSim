import '@testing-library/jest-dom/vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { DashboardPage } from './DashboardPage'

describe('DashboardPage', () => {
  it('renders scenario prompt input and populates sample scenario on click', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => [],
      }),
    )

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    )

    await screen.findByText(/0 saved/i)

    const textarea = screen.getByPlaceholderText(
      /Describe a world, conflict, experiment or situation/i,
    ) as HTMLTextAreaElement
    const generateBtn = screen.getByRole('button', { name: /Generate World/i })
    expect(generateBtn).toBeDisabled()

    fireEvent.click(screen.getByText(/Cross-Universe Combat/i))
    expect(textarea.value).toContain('Goku and Saitama')
    expect(generateBtn).toBeEnabled()
  })
})
