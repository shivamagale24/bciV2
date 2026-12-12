import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { AppRoutes } from "../App";
import apiClient from "../api/client";

vi.mock("../api/client", async (importOriginal) => {
  const actual = await importOriginal();
  return {
    ...actual,
    default: {
      get: vi.fn(),
      post: vi.fn(),
      put: vi.fn(),
      interceptors: {
        request: { use: vi.fn() },
        response: { use: vi.fn() },
      },
    },
  };
});

function renderAt(route = "/login") {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[route]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

describe("NeuroCare-BCI Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("renders login page with medical disclaimer and validates empty input", async () => {
    renderAt("/login");
    expect(screen.getByText(/NeuroCare-BCI/i)).toBeInTheDocument();
    expect(
      screen.getByText(/Academic prototype\. Not a medical device\. No diagnosis or clinical decision-making\./i)
    ).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(screen.getByRole("alert")).toHaveTextContent(/please enter both username and password/i);
  });

  it("logs in as staff and renders dashboard summary and patients module", async () => {
    apiClient.post.mockResolvedValueOnce({
      data: {
        access_token: "fake-jwt",
        user: { user_id: 2, username: "staff", role: "staff" },
      },
    });
    apiClient.get.mockResolvedValueOnce({
      data: {
        total_patients: 4,
        total_appointments: 3,
        scheduled_appointments: 2,
        icu_total_beds: 6,
        icu_available_beds: 3,
        icu_occupied_beds: 2,
        icu_maintenance_beds: 1,
        total_bills: 3,
        pending_bills: 2,
        total_bci_runs: 1,
        recent_appointments: [],
        recent_bci_results: [],
      },
    });

    renderAt("/login");
    await userEvent.type(screen.getByLabelText(/username/i), "staff");
    await userEvent.type(screen.getByLabelText(/password/i), "StaffDemo@123");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByText(/Hospital & BCI Overview/i)).toBeInTheDocument();
    });
    expect(screen.getByText("3 / 6")).toBeInTheDocument();
  });

  it("runs BCI classification for technical_operator and displays predicted class and confidence", async () => {
    localStorage.setItem("neurocare_token", "op-jwt");
    localStorage.setItem(
      "neurocare_user",
      JSON.stringify({ user_id: 3, username: "operator", role: "technical_operator" })
    );

    apiClient.get
      .mockResolvedValueOnce({
        data: [{ dataset_id: "sub-1_run-0", subject: "sub-1", run: "run-0", task: "imagery", source: "nemar-nm000141" }],
      })
      .mockResolvedValueOnce({ data: [] })
      .mockResolvedValueOnce({
        data: [
          {
            result_id: 1,
            dataset_id: "sub-1_run-0",
            predicted_label: "rest",
            confidence: 0.4049,
            processed_by: 3,
            processed_by_username: "operator",
            created_at: new Date().toISOString(),
          },
        ],
      });

    apiClient.post.mockResolvedValueOnce({
      data: {
        status: "completed",
        result_id: 1,
        dataset_id: "sub-1_run-0",
        result: {
          label: "rest",
          confidence: 0.4049,
          model_name: "RandomForest",
          epochs_processed: 78,
          class_probabilities: { left_tap: 0.2907, right_tap: 0.3044, rest: 0.4049 },
          signal_summary: { subject: "sub-1", sfreq_hz: 256, n_channels: 19, dropped_bad_epochs: 42 },
        },
      },
    });

    renderAt("/bci");
    await waitFor(() => {
      expect(screen.getByText(/sub-1_run-0/i)).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /run eeg classification/i }));
    await waitFor(() => {
      expect(screen.getByText(/Latest Classification Result/i)).toBeInTheDocument();
    });
    expect(screen.getAllByText("rest").length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/40\.49%/).length).toBeGreaterThanOrEqual(1);
  });
});
